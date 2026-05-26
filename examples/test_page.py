#!/usr/bin/env python3
"""Print a self-test page on the OKI Microline 1120.

Usage:
    # Print to the actual printer:
    uv run python examples/test_page.py

    # Print to a specific device:
    uv run python examples/test_page.py --device /dev/usb/lp1

    # Dry run — write to a file instead:
    uv run python examples/test_page.py --file output.bin
"""

import argparse

from microline import Printer, DeviceTransport, FileTransport


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Print a self-test page on the OKI Microline 1120."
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
        print(f"Dry run: writing to {args.output_file}")
    else:
        transport = DeviceTransport(args.device)
        print(f"Printing to {args.device}")

    with Printer(transport) as p:
        p.set_page_length_lines(66)

        with p.bold():
            with p.double_width():
                p.writeln("=== OKI ML1120 Self-Test ===")

        p.line_feed()

        with p.bold():
            p.writeln("This line is bold.")

        with p.underline():
            p.writeln("This line is underlined.")

        with p.condensed():
            p.writeln("This line is condensed (17 cpi equivalent).")

        with p.double_width():
            p.writeln("This line is double-width.")

        with p.double_height():
            p.writeln("This line is double-height.")

        p.line_feed()

        p.set_pitch(10)
        p.writeln("10 cpi: The quick brown fox jumps over the lazy dog.")

        p.set_pitch(12)
        p.writeln("12 cpi: The quick brown fox jumps over the lazy dog.")

        p.set_pitch(17)
        p.writeln("17 cpi: The quick brown fox jumps over the lazy dog.")

        p.set_pitch(10)  # reset to default
        p.line_feed()

        p.writeln("Turkish: \u00e7 \u00c7 \u011f \u011e \u0131 \u0130 \u00f6 \u00d6 \u015f \u015e \u00fc \u00dc")

        p.line_feed()

        with p.bold():
            p.writeln("=== END ===")

        p.form_feed()

    print("Done.")


if __name__ == "__main__":
    main()
