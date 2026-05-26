#!/usr/bin/env python3
"""Diagnostic page for the OKI Microline 1120.

Tests characters and a tiny bitmap to pinpoint what works and what doesn't.

Usage:
    uv run python examples/test_diagnostic.py --file diag.bin
    # then: cat diag.bin > /dev/usb/lp0
"""

import argparse

from microline import Printer, DeviceTransport, FileTransport, MemoryTransport
from microline import codes


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Print a diagnostic page on the OKI Microline 1120."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--device",
        default="/dev/usb/lp0",
        help="Device file path (default: /dev/usb/lp0)",
    )
    group.add_argument(
        "--file",
        dest="output_file",
        help="Write to a file instead of the printer (dry run)",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()

    if args.output_file:
        transport = FileTransport(args.output_file)
        print(f"Writing to {args.output_file}")
    else:
        transport = DeviceTransport(args.device)
        print(f"Printing to {args.device}")

    with Printer(transport, code_page="cp857") as p:
        p.set_page_length_lines(66)
        p.set_pitch(12)

        # ── Section 1: Basic text ────────────────────────────
        with p.bold():
            p.writeln("=== DIAGNOSTIC PAGE ===")
        p.line_feed()

        # ── Section 2: ASCII printable range ─────────────────
        p.writeln("ASCII 32-126:")
        # Print all printable ASCII in one go
        p.writeln("".join(chr(c) for c in range(32, 127)))
        p.line_feed()

        # ── Section 3: Degree sign and special chars ─────────
        p.writeln("DEGREE SIGN TEST:")
        p.writeln("  Temperature: 18\u00b0C  (expect degree between 8 and C)")
        p.writeln("  cp857 byte F8h = \u00b0")
        p.line_feed()

        # ── Section 4: Turkish characters ────────────────────
        p.writeln("TURKISH CHARS:")
        p.writeln("  \u00e7\u00c7 \u011f\u011e \u0131\u0130 \u00f6\u00d6 \u015f\u015e \u00fc\u00dc")
        p.writeln("  Saat be\u015f, hava g\u00fczel, \u0130stanbul'\u0131 \u00f6zledim.")
        p.line_feed()

        # ── Section 5: Box-drawing / line chars ──────────────
        # cp857 box-drawing characters (same positions as cp437)
        p.writeln("BOX-DRAWING CHARS (cp857 upper half):")
        # Single line box: top-left, horizontal, top-right
        # cp857: \xda=top-left  \xc4=horiz  \xbf=top-right
        #        \xb3=vert                   \xb3=vert
        #        \xc0=bot-left  \xc4=horiz  \xd9=bot-right
        box_top = "\u250c" + "\u2500" * 20 + "\u2510"
        box_mid = "\u2502" + " Box drawing test  " + "\u2502"
        box_bot = "\u2514" + "\u2500" * 20 + "\u2518"

        # These are Unicode box chars — check if cp857 can encode them
        # cp857 has them at the same positions as cp437
        try:
            p.writeln("  " + box_top)
            p.writeln("  " + box_mid)
            p.writeln("  " + box_bot)
        except UnicodeEncodeError:
            p.writeln("  (Unicode box chars failed, trying raw cp857 bytes)")
            p.raw(b"  \xda" + b"\xc4" * 20 + b"\xbf\n")
            p.raw(b"  \xb3 Box drawing test  \xb3\n")
            p.raw(b"  \xc0" + b"\xc4" * 20 + b"\xd9\n")
        p.line_feed()

        # Also try raw cp857 bytes directly
        p.writeln("RAW CP857 BOX (bytes):")
        p.raw(b"  \xda" + b"\xc4" * 20 + b"\xbf")
        p.line_feed()
        p.raw(b"  \xb3 Raw byte box test \xb3")
        p.line_feed()
        p.raw(b"  \xc0" + b"\xc4" * 20 + b"\xd9")
        p.line_feed()
        p.line_feed()

        # ── Section 6: Upper-half character dump ─────────────
        p.writeln("CP857 UPPER HALF (128-255) - 16 per row:")
        for row_start in range(128, 256, 16):
            label = f"  {row_start:3d}-{row_start+15:3d}: "
            p.raw(label.encode("ascii"))
            p.raw(bytes(range(row_start, row_start + 16)))
            p.line_feed()
        p.line_feed()

        # ── Section 7: Tiny bitmap image ─────────────────────
        p.writeln("BIT IMAGE TEST (8x8 smiley, single density):")

        # A simple 8x8 smiley face pattern, 1 byte per column:
        # Each byte = 8 vertical pins, MSB = top pin
        smiley = bytes([
            0b00111100,  # col 0:  ..XXXX..
            0b01000010,  # col 1:  .X....X.
            0b10100101,  # col 2:  X.X..X.X  (eyes)
            0b10000001,  # col 3:  X......X
            0b10100101,  # col 4:  X.X..X.X  (smile corners)
            0b10011001,  # col 5:  X..XX..X  (smile)
            0b01000010,  # col 6:  .X....X.
            0b00111100,  # col 7:  ..XXXX..
        ])

        p.raw(b"  ")
        p.set_line_spacing(24)  # 24/216 = tight spacing for graphics
        p.bit_image(smiley, mode=0)  # mode 0 = single density (60 dpi)
        p.line_feed()
        p.reset_line_spacing()
        p.line_feed()

        # ── Section 8: Wider bitmap bar ──────────────────────
        p.writeln("BIT IMAGE BAR (120 cols, double density):")

        # Alternating black/white vertical stripes, 120 columns
        bar = bytes([0xFF if i % 2 == 0 else 0x00 for i in range(120)])
        p.raw(b"  ")
        p.set_line_spacing(24)
        p.bit_image(bar, mode=1)  # mode 1 = double density (120 dpi)
        p.line_feed()
        p.reset_line_spacing()
        p.line_feed()

        # ── Section 9: Solid black bar ───────────────────────
        p.writeln("SOLID BLACK BAR (60 cols, single density):")
        solid = bytes([0xFF] * 60)
        p.raw(b"  ")
        p.set_line_spacing(24)
        p.bit_image(solid, mode=0)
        p.line_feed()
        p.reset_line_spacing()
        p.line_feed()

        # ── Done ─────────────────────────────────────────────
        with p.bold():
            p.writeln("=== END DIAGNOSTIC ===")
        p.form_feed()

    print("Done.")


if __name__ == "__main__":
    main()
