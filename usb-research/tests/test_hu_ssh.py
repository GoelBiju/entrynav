"""Offline tests for the SSH helper's credential and command handling."""

import argparse
import tempfile
import unittest
from pathlib import Path
import sys


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import hu_ssh  # noqa: E402


class HuSshTests(unittest.TestCase):
    def args(self, **overrides):
        values = {
            "host": "192.0.2.10",
            "user": None,
            "hostkey": "SHA256:test-host-key",
            "ini": None,
            "plink": "plink",
            "command": "id",
        }
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_password_environment_is_required_when_no_ini(self):
        with self.assertRaises(hu_ssh.ConfigError):
            hu_ssh.resolve_connection(self.args(), environ={})

    def test_host_key_is_required(self):
        with self.assertRaises(hu_ssh.ConfigError):
            hu_ssh.resolve_connection(
                self.args(hostkey=None),
                environ={"ENTRYNAV_SSH_PASSWORD": "test-password"},
            )

    def test_ini_supplies_credentials_and_username(self):
        with tempfile.TemporaryDirectory() as tmp:
            ini = Path(tmp) / "private.ini"
            ini.write_text(
                "[ssh]\nusername=root\npassword=test-password\n"
                "hostkey_sha256=SHA256:test-host-key\n"
            )
            connection = hu_ssh.resolve_connection(
                self.args(ini=str(ini), hostkey=None), environ={}
            )
        self.assertEqual(connection.username, "root")
        self.assertEqual(connection.password, "test-password")
        self.assertEqual(connection.hostkey, "SHA256:test-host-key")

    def test_environment_password_takes_precedence_over_ini(self):
        with tempfile.TemporaryDirectory() as tmp:
            ini = Path(tmp) / "private.ini"
            ini.write_text("[ssh]\npassword=ini-password\n")
            connection = hu_ssh.resolve_connection(
                self.args(ini=str(ini)),
                environ={"ENTRYNAV_SSH_PASSWORD": "env-password"},
            )
        self.assertEqual(connection.password, "env-password")

    def test_plink_command_uses_password_file_not_password_arg(self):
        connection = hu_ssh.Connection(
            host="192.0.2.10",
            username="root",
            hostkey="SHA256:test-host-key",
            password="test-password",
            plink="plink",
        )
        command = hu_ssh.build_plink_command(
            connection, "/tmp/password-file", "id"
        )
        self.assertIn("-pwfile", command)
        self.assertIn("/tmp/password-file", command)
        self.assertNotIn("test-password", " ".join(command))
        self.assertIn("root@192.0.2.10", command)


if __name__ == "__main__":
    unittest.main()
