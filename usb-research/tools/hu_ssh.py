#!/usr/bin/env python3
"""Run an explicit command on an EntryNav1 head unit through PuTTY plink.

The tool contains no credential, default head-unit address or host-key value.
It pins the supplied host key, loads the password from the environment or a
private INI file, and passes it to plink through a temporary file.
"""

from __future__ import annotations

import argparse
import configparser
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence


ENV_PASSWORD_NAMES = ("ENTRYNAV_SSH_PASSWORD", "ENTRYNAV_ROOT_PASSWORD")
ENV_HOSTKEY = "ENTRYNAV_SSH_HOSTKEY"
ENV_PLINK = "ENTRYNAV_PLINK"


class ConfigError(RuntimeError):
    """Raised when required private connection data is missing or invalid."""


@dataclass(frozen=True)
class Connection:
    host: str
    username: str
    hostkey: str
    password: str
    plink: str


def _read_ini(path: Optional[str]) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    if path:
        ini = Path(path).expanduser()
        if not ini.is_file():
            raise ConfigError(f"INI file not found: {ini}")
        if not parser.read(ini):
            raise ConfigError(f"could not read INI file: {ini}")
    return parser


def _ini_value(
    parser: configparser.ConfigParser, section: str, option: str
) -> str:
    if parser.has_section(section):
        return parser.get(section, option, fallback="").strip()
    return ""


def resolve_connection(args: argparse.Namespace, environ: Optional[dict] = None) -> Connection:
    """Resolve private connection data without ever putting it in argv."""

    env = os.environ if environ is None else environ
    parser = _read_ini(args.ini)

    host = (args.host or "").strip()
    if not host:
        raise ConfigError("--host is required; no default head-unit address is built in")

    password = ""
    for name in ENV_PASSWORD_NAMES:
        password = env.get(name, "")
        if password:
            break
    if not password:
        password = _ini_value(parser, "ssh", "password")
    if not password:
        raise ConfigError(
            "no SSH password: set ENTRYNAV_SSH_PASSWORD, ENTRYNAV_ROOT_PASSWORD "
            "or [ssh] password in the private INI"
        )

    hostkey = (
        args.hostkey
        or env.get(ENV_HOSTKEY, "")
        or _ini_value(parser, "ssh", "hostkey_sha256")
    ).strip()
    if not hostkey:
        raise ConfigError(
            "no pinned host key: use --hostkey, ENTRYNAV_SSH_HOSTKEY or "
            "[ssh] hostkey_sha256"
        )

    username = (
        args.user or _ini_value(parser, "ssh", "username") or "root"
    ).strip()
    plink = (args.plink or env.get(ENV_PLINK, "") or "plink").strip()
    return Connection(host, username, hostkey, password, plink)


def build_plink_command(
    connection: Connection,
    password_file: str,
    remote_command: str,
) -> list[str]:
    """Build a plink invocation that does not expose the password in argv."""

    return [
        connection.plink,
        "-ssh",
        "-batch",
        "-hostkey",
        connection.hostkey,
        "-pwfile",
        password_file,
        f"{connection.username}@{connection.host}",
        remote_command,
    ]


def _run(connection: Connection, remote_command: str) -> int:
    descriptor, password_path = tempfile.mkstemp(prefix="entrynav1-pw-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(connection.password)
            handle.write("\n")
        os.chmod(password_path, 0o600)
        command = build_plink_command(connection, password_path, remote_command)
        return subprocess.run(command).returncode
    except FileNotFoundError as exc:
        raise ConfigError(f"plink executable not found: {connection.plink}") from exc
    finally:
        try:
            os.unlink(password_path)
        except FileNotFoundError:
            pass


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run a command on an EntryNav1 through PuTTY plink with a pinned "
            "host key. The password comes from ENTRYNAV_SSH_PASSWORD, "
            "ENTRYNAV_ROOT_PASSWORD or a private INI file."
        )
    )
    parser.add_argument("--host", help="head-unit IPv4 address (required)")
    parser.add_argument("--user", help="SSH username (default: INI value or root)")
    parser.add_argument(
        "--hostkey",
        help="pinned plink host-key fingerprint, e.g. SHA256:<base64>",
    )
    parser.add_argument(
        "--ini",
        help="private INI file containing an [ssh] section",
    )
    parser.add_argument(
        "--plink",
        help="path to plink (default: ENTRYNAV_PLINK or plink on PATH)",
    )
    parser.add_argument("command", help="explicit remote shell command to run")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        connection = resolve_connection(args)
        return _run(connection, args.command)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
