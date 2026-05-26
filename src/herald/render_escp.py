"""Render composed Herald text into an ESC/P byte stream for the OKI ML-1120."""

from __future__ import annotations

import re
from typing import Any

from microline import Printer, MemoryTransport, png_to_strips
from microline import codes

# At 12 cpi, 96 chars = 8 inches.  At 120 dpi double-density, that's 960 dots.
CPI = 12
PAGE_LINES = 66
IMAGE_WIDTH_DOTS = 960
# 8 pins per strip, at 24/216 inch per strip (no gap between passes)
STRIP_LINE_SPACING = 24

# Pattern to detect the comic placeholder box.
# The box starts with +---...---+ and contains "(bit-image on paper)".
_BOX_TOP = re.compile(r"^\+\-{2,}\+$")
_BOX_BOTTOM = _BOX_TOP
_PLACEHOLDER = "(bit-image on paper)"


def _find_comic_region(lines: list[str]) -> tuple[int, int] | None:
    """Find the line range [start, end) of the comic placeholder box.

    Returns None if no placeholder is found.
    """
    placeholder_line = None
    for i, line in enumerate(lines):
        if _PLACEHOLDER in line:
            placeholder_line = i
            break

    if placeholder_line is None:
        return None

    # Walk backwards to find the top border
    start = placeholder_line
    for i in range(placeholder_line - 1, -1, -1):
        stripped = lines[i].strip()
        if _BOX_TOP.match(stripped):
            start = i
            break

    # Walk forwards to find the bottom border
    end = placeholder_line + 1
    for i in range(placeholder_line + 1, len(lines)):
        stripped = lines[i].strip()
        if _BOX_BOTTOM.match(stripped):
            end = i + 1
            break

    return (start, end)


def render_escp(text: str, cartoon: dict[str, Any] | None = None) -> bytes:
    """Convert composed Herald page text into ESC/P bytes.

    Args:
        text: The composed page text (96 chars × 66 lines).
        cartoon: The cartoon connector data dict, containing ``img_bytes``
            for the xkcd comic.  If None or missing ``img_bytes``, the
            placeholder text is printed as-is.

    Returns:
        Raw ESC/P byte stream ready to send to the printer.
    """
    transport = MemoryTransport()

    with Printer(transport) as p:
        p.set_page_length_lines(PAGE_LINES)
        p.set_pitch(CPI)

        lines = text.split("\n")

        # Find the comic region (if any) so we can replace it with bit-image
        comic_region = None
        img_bytes = None
        if cartoon and cartoon.get("img_bytes"):
            comic_region = _find_comic_region(lines)
            if comic_region is not None:
                img_bytes = cartoon["img_bytes"]

        i = 0
        while i < len(lines):
            if comic_region and i == comic_region[0] and img_bytes:
                # Print the bit-image in place of the placeholder box
                _print_comic(p, img_bytes)
                i = comic_region[1]
            else:
                p.writeln(lines[i])
                i += 1

        p.form_feed()

    return transport.getvalue()


def _print_comic(p: Printer, img_bytes: bytes) -> None:
    """Print the xkcd comic as a 1-bit image using ESC/P bit-image mode."""
    strips = list(png_to_strips(img_bytes, width_dots=IMAGE_WIDTH_DOTS))

    # Switch to graphics line spacing (no gap between 8-pin passes)
    p.set_line_spacing(STRIP_LINE_SPACING)

    for strip in strips:
        p.bit_image(strip, mode=1)
        p.line_feed()

    # Restore normal line spacing
    p.reset_line_spacing()
