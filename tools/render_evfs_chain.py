#!/usr/bin/env python3
"""Render the EntryNav1 EVFS exploitation-chain overview.

This is a documentation graphic, not a flashing tool. It uses the verified
developer evidence recorded in the research repository and renders both PNG and
SVG versions into docs/.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path(__file__).resolve().parent.parent / "docs"
STEM = "evfs-exploit-chain"

BG = "#F2F5F9"
INK = "#14253B"
MUTED = "#5B6B80"
WHITE = "#FFFFFF"
HEADER = "#0D2238"
HEADER_MUTED = "#C5D5E8"

BLUE = "#2D63A8"
BLUE_FILL = "#F1F7FF"
BLUE_EDGE = "#C5D8F1"
BLUE_LIGHT = "#DCEAFB"

ORANGE = "#B85A20"
ORANGE_FILL = "#FFF7EF"
ORANGE_EDGE = "#F0CCAD"
ORANGE_LIGHT = "#FBE4CD"

GREEN = "#157865"
GREEN_FILL = "#F0FAF6"
GREEN_EDGE = "#ACDACD"
GREEN_LIGHT = "#D9F1E8"

FONT = "Avenir Next"


def rounded_box(ax, x, y, w, h, *, fc, ec="none", lw=1.0, r=1.2, z=2, alpha=1.0):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        linewidth=lw,
        edgecolor=ec,
        facecolor=fc,
        alpha=alpha,
        zorder=z,
    )
    ax.add_patch(patch)
    return patch


def shadow_card(ax, x, y, w, h, *, fc, ec, lw=1.0, r=1.25, z=2):
    rounded_box(
        ax, x + 0.22, y - 0.24, w, h, fc="#17324F", ec="none", lw=0, r=r,
        z=z - 1, alpha=0.08,
    )
    return rounded_box(ax, x, y, w, h, fc=fc, ec=ec, lw=lw, r=r, z=z)


def main() -> int:
    plt.rcParams["font.family"] = FONT
    plt.rcParams["svg.fonttype"] = "path"

    fig = plt.figure(figsize=(18, 10.6), dpi=200, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Header
    ax.add_patch(plt.Rectangle((0, 88), 100, 12, facecolor=HEADER, edgecolor="none", zorder=0))
    ax.text(
        3.4, 97.3, "EntryNav1 EVFS exploit chain", color=WHITE, fontsize=27.5,
        fontweight="bold", va="top", ha="left", zorder=2,
    )
    ax.text(
        3.45, 92.4,
        "Before: no shell over ENET.  After: root SSH via a temporary EVFS patch, then stock-code debug mode. The flash also overwrites /coding and the SVK record.",
        color=HEADER_MUTED, fontsize=12.2, va="top", ha="left", zorder=2,
    )
    rounded_box(ax, 82.2, 92.2, 14.4, 4.1, fc="#D97706", ec="none", r=1.0, z=2)
    ax.text(89.4, 94.25, "RESEARCH ONLY", color=WHITE, fontsize=10.5, fontweight="bold",
            ha="center", va="center", zorder=3)

    # Prerequisites
    ax.text(3.4, 84.2, "PREREQUISITES  ·  WHAT HAS TO BE TRUE FIRST", color=MUTED,
            fontsize=9.7, fontweight="bold", va="top", ha="left")
    prereqs = [
        "Exact EVFS match",
        "ENET gateway + raw UDS",
        "BTLD 00001ABA L3 key",
        "Bench + stable power",
        "Stock EVFS backup",
        "Own coding backup",
    ]
    chip_x = 3.4
    chip_gap = 1.0
    chip_w = (93.2 - chip_gap * 5) / 6
    for label in prereqs:
        rounded_box(
            ax, chip_x, 77.1, chip_w, 4.6, fc=WHITE, ec="#CCD9E8", lw=0.9, r=1.1, z=2,
        )
        ax.text(chip_x + chip_w / 2, 79.4, label, color=INK, fontsize=8.9,
                ha="center", va="center", zorder=3)
        chip_x += chip_w + chip_gap

    # Steps
    card_w = 14.2
    card_gap = 1.7
    card_x0 = 3.4
    card_y = 39.0
    card_h = 29.8
    card_top = card_y + card_h

    colors = {
        "blue": (BLUE_FILL, BLUE_EDGE, BLUE, BLUE_LIGHT),
        "orange": (ORANGE_FILL, ORANGE_EDGE, ORANGE, ORANGE_LIGHT),
        "green": (GREEN_FILL, GREEN_EDGE, GREEN, GREEN_LIGHT),
    }

    steps = [
        {
            "color": "blue",
            "title": "MATCH + BACK UP",
            "lines": [
                "• EVFS 00002465",
                "  130.026.001",
                "• debug_mode_manager",
                "  -3.9.0",
                "• Read this car's F15A",
                "• Back up NCD/CPS + /coding",
                "• Bench + stock backup",
            ],
        },
        {
            "color": "blue",
            "title": "OPEN PROGRAMMING",
            "lines": [
                "• Prepare flash mode",
                "• 10 02  Programming",
                "• 27 11 -> 27 12",
                "  BTLD L3 authentication",
                "• 2E F15A  fingerprint",
                "• Erase EVFS",
            ],
        },
        {
            "color": "orange",
            "title": "FLASH PATCHED EVFS",
            "lines": [
                "• 8 B header @ 0x03500000",
                "• 30,223,318 B LZMA",
                "  @ 0x03500020",
                "• Stock 396 B descriptor",
                "  @ 0x07FFFE00 retained",
                "• CheckMemory = mismatch",
                "• Boot proceeds (observed)",
            ],
        },
        {
            "color": "orange",
            "title": "TEMPORARY ROOT",
            "lines": [
                "• Patched EVFS boots",
                "• check_debug_mode() = 0",
                "• Debug branch runs",
                "• SSHD + debug firewall",
                "  start on ENET",
                "• Root SSH on :22",
                "• No USB dongle needed",
            ],
        },
        {
            "color": "green",
            "title": "FINALIZE + CLEANUP",
            "lines": [
                "• Save original /var switch",
                "• Write 04 86 to /var switch",
                "• Restore original manager",
                "• Reboot",
                "• Clear residual flash +",
                "  CommunicationControl modes",
                "• Display returns (observed)",
            ],
        },
        {
            "color": "green",
            "title": "RESTORE CODING",
            "lines": [
                "• Restore own NCD/CPS",
                "• Restore /coding files",
                "• Full iDrive menu returns",
                "• Stock manager reads /var",
                "  and starts SSHD/firewall",
                "• SSH survives reboot",
                "• F101 SVK placeholder open",
            ],
        },
    ]

    phase_labels = [
        (0, 2, "1  ·  OBTAIN PROGRAMMING ACCESS", BLUE),
        (2, 4, "2  ·  TEMPORARY ROOT WINDOW", ORANGE),
        (4, 6, "3  ·  FINALIZE, CLEAN & RESTORE", GREEN),
    ]
    for start, end, label, color in phase_labels:
        x1 = card_x0 + start * (card_w + card_gap)
        x2 = card_x0 + (end - 1) * (card_w + card_gap) + card_w
        ax.plot([x1, x2], [72.1, 72.1], color=color, alpha=0.35, lw=1.0, zorder=1)
        ax.text(
            (x1 + x2) / 2, 72.1, label, color=color, fontsize=9.3,
            fontweight="bold", ha="center", va="center", zorder=2,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": BG, "edgecolor": "none"},
        )

    for i, step in enumerate(steps):
        x = card_x0 + i * (card_w + card_gap)
        fill, edge, accent, _ = colors[step["color"]]
        shadow_card(ax, x, card_y, card_w, card_h, fc=fill, ec=edge, lw=1.0, r=1.2, z=3)
        ax.text(
            x + 1.05, card_top - 1.55, f"{i + 1:02d}", color=accent,
            fontsize=17.0, fontweight="bold", va="top", ha="left", zorder=4,
        )
        ax.text(
            x + 4.05, card_top - 1.9, step["title"], color=INK,
            fontsize=11.9, fontweight="bold", va="top", ha="left", zorder=4,
        )
        ax.plot(
            [x + 1.05, x + card_w - 1.05],
            [card_top - 7.1, card_top - 7.1],
            color=edge, lw=1.0, zorder=4,
        )
        body_y = card_top - 9.25
        for j, line in enumerate(step["lines"]):
            ax.text(
                x + 1.15, body_y - j * 2.38, line, color=INK,
                fontsize=10.55, va="top", ha="left", zorder=4,
            )

    # Arrows between steps
    mid_y = card_y + card_h * 0.46
    for i in range(5):
        x_left = card_x0 + i * (card_w + card_gap) + card_w
        x_right = card_x0 + (i + 1) * (card_w + card_gap)
        ax.add_patch(
            FancyArrowPatch(
                (x_left + 0.12, mid_y), (x_right - 0.12, mid_y),
                arrowstyle="-|>", mutation_scale=18, linewidth=1.8,
                color="#718196", shrinkA=0, shrinkB=0, zorder=2,
            )
        )

    # Bottom-left panel: what changes
    panel_y = 6.8
    panel_h = 26.5
    left_x = 3.4
    left_w = 50.4
    shadow_card(ax, left_x, panel_y, left_w, panel_h, fc=WHITE, ec="#D6E0EC", lw=1.0, r=1.25, z=2)
    ax.text(left_x + 1.1, panel_y + panel_h - 1.55, "WHAT ACTUALLY CHANGES?",
            color=INK, fontsize=12.8, fontweight="bold", va="top", ha="left", zorder=4)
    ax.text(left_x + left_w - 1.1, panel_y + panel_h - 1.75, "temporary access vs lasting state",
            color=MUTED, fontsize=9.1, va="top", ha="right", zorder=4)

    sub_y = panel_y + 2.2
    sub_h = panel_h - 5.5
    temp_x = left_x + 1.1
    temp_w = 23.6
    persist_x = temp_x + temp_w + 1.2
    persist_w = 23.6
    for sx, sw, title, fill, edge, accent, lines in [
        (
            temp_x, temp_w, "TEMPORARY  ·  EVFS IMAGE", ORANGE_FILL, ORANGE_EDGE, ORANGE,
            [
                "• Patched EVFS written via UDS",
                "• Overwrites /coding + SVK record",
                "• Original manager restored",
                "• Stock SWE descriptor kept",
                "• CheckMemory = 01 at flash time",
                "• Not re-run after file restore",
                "• Optional stock reflash untested",
            ],
        ),
        (
            persist_x, persist_w, "PERSISTENCE  ·  /var SWITCH", GREEN_FILL, GREEN_EDGE, GREEN,
            [
                "• 04 86 in /var switch",
                "• Separate ext4 /var mount",
                "• Original manager reads it",
                "• SSH returns after reboot",
                "• NCD/CPS + /coding restored",
                "• Full iDrive menu returns",
            ],
        ),
    ]:
        rounded_box(ax, sx, sub_y, sw, sub_h, fc=fill, ec=edge, lw=0.9, r=1.0, z=3)
        ax.text(sx + 0.95, sub_y + sub_h - 1.35, title, color=accent, fontsize=9.55,
                fontweight="bold", va="top", ha="left", zorder=4)
        for j, line in enumerate(lines):
            ax.text(sx + 0.95, sub_y + sub_h - 5.25 - j * 2.28, line, color=INK,
                    fontsize=9.5, va="top", ha="left", zorder=4)

    # Bottom-right panel: why it works
    right_x = left_x + left_w + 1.0
    right_w = 100 - 3.4 - right_x
    shadow_card(ax, right_x, panel_y, right_w, panel_h, fc=WHITE, ec="#D6E0EC", lw=1.0, r=1.25, z=2)
    ax.text(right_x + 1.1, panel_y + panel_h - 1.55, "WHY IT WORKS",
            color=INK, fontsize=12.8, fontweight="bold", va="top", ha="left", zorder=4)
    ax.text(right_x + right_w - 1.1, panel_y + panel_h - 1.75, "the trust-boundary gap",
            color=MUTED, fontsize=9.1, va="top", ha="right", zorder=4)
    why = [
        "• Uses valid L3 programming authority.",
        "• Keeps the stock SWE descriptor — no re-signing.",
        "• No F028/L5 approval and no E-Sys required.",
        "• Boot proceeds even though CheckMemory = 01.",
        "• EVFS is the only partition written; BTLD survives.",
        "• It erases /coding + SVK; coding restore is partial.",
        "• Raw HSFZ/UDS over ENET; root SSH on port 22.",
    ]
    for j, line in enumerate(why):
        ax.text(right_x + 1.1, panel_y + panel_h - 5.65 - j * 2.38, line, color=INK,
                fontsize=10.25, va="top", ha="left", zorder=4)

    # Footer: evidence and open items
    footer_x = 3.4
    footer_y = 0.7
    footer_w = 93.2
    footer_h = 4.75
    rounded_box(ax, footer_x, footer_y, footer_w, footer_h, fc="#E8EEF5",
                ec="#D5DEE9", lw=0.8, r=0.9, z=2)
    ax.text(
        footer_x + 1.0, footer_y + 3.55,
        "EVIDENCE  Two developer units report success (bench + F31 car). Corrected offline "
        "rebuild matches the hardware-tested SWFL; first pack's 12 hashes matched.",
        color=MUTED, fontsize=8.55, va="top", ha="left", zorder=3,
    )
    ax.text(
        footer_x + 1.0, footer_y + 1.65,
        "OPEN  Our own car  ·  tested stock-EVFS restore  ·  cold power  ·  final CheckMemory  ·  "
        "F101 placeholder.  No vehicle writes by this project.",
        color=MUTED, fontsize=8.55, va="top", ha="left", zorder=3,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{STEM}.png", dpi=200, facecolor=BG)
    svg_path = OUT_DIR / f"{STEM}.svg"
    fig.savefig(svg_path, facecolor=BG)
    # Matplotlib's SVG path output leaves trailing spaces on wrapped path lines.
    # They are not significant; normalize them so git diff --check stays clean.
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_path.read_text().splitlines()) + "\n"
    )
    plt.close(fig)
    print(f"wrote {OUT_DIR / (STEM + '.png')}")
    print(f"wrote {OUT_DIR / (STEM + '.svg')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
