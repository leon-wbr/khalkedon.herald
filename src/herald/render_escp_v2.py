"""Render composed Herald text into an enhanced ESC/P byte stream.

Version 2 uses additional ML-1120 (9-pin) features for a more polished output:
  - Double-width + double-height masthead title
  - Outlined character style for the masthead subtitle
  - Emphasized (bold) section headers
  - Double-strike for the editorial box
  - Same bit-image comic support as v1
"""

from __future__ import annotations

import re
from typing import Any

from microline import Printer, MemoryTransport, png_to_strips
from microline import codes

CPI = 12
PAGE_LINES = 66
PAGE_WIDTH = 96
IMAGE_WIDTH_DOTS = 960
STRIP_LINE_SPACING = 24

# Pattern to detect the comic placeholder box.
_BOX_TOP = re.compile(r"^\+\-{2,}\+$")
_BOX_BOTTOM = _BOX_TOP
_PLACEHOLDER = "(bit-image on paper)"

# Pattern to detect section rule lines: --[ TITLE ]---...
_SECTION_RULE = re.compile(r"^(\s*)--\[\s+.+\s+\]--")

# Pattern for masthead title (letterspaced THE KHALKEDON HERALD)
_MASTHEAD_TITLE = re.compile(r"T\s+H\s+E\s+.*K\s+H\s+A\s+L\s+K\s+E\s+D\s+O\s+N")

# Pattern for editor's box top
_EDITOR_BOX = re.compile(r"FROM THE EDITOR'S DESK")

# Pattern for seismic banner content
_SEISMIC = re.compile(r"SEISMIC ACTIVITY")

# Full-width rule lines
_RULE_EQUALS = re.compile(r"^={10,}$")
_RULE_DASH = re.compile(r"^-{10,}$")


def _find_comic_region(lines: list[str]) -> tuple[int, int] | None:
    """Find the line range [start, end) of the comic placeholder box."""
    placeholder_line = None
    for i, line in enumerate(lines):
        if _PLACEHOLDER in line:
            placeholder_line = i
            break

    if placeholder_line is None:
        return None

    start = placeholder_line
    for i in range(placeholder_line - 1, -1, -1):
        stripped = lines[i].strip()
        if _BOX_TOP.match(stripped):
            start = i
            break

    end = placeholder_line + 1
    for i in range(placeholder_line + 1, len(lines)):
        stripped = lines[i].strip()
        if _BOX_BOTTOM.match(stripped):
            end = i + 1
            break

    return (start, end)


def _center_for_double_width(text: str, page_width: int) -> str:
    """Extract the core text content and center it for double-width printing.

    In double-width mode, each character takes 2x the space, so we only
    have page_width/2 effective character slots.
    """
    stripped = text.strip()
    half = page_width // 2
    if len(stripped) > half:
        stripped = stripped[:half]
    return stripped.center(half)


def render_escp_v2(text: str, cartoon: dict[str, Any] | None = None) -> bytes:
    """Convert composed Herald page text into enhanced ESC/P bytes.

    Uses double-width/height for the masthead, emphasized text for
    section headers, double-strike for the editorial, and outlined
    character styles where supported.

    Args:
        text: The composed page text (96 chars x 66 lines).
        cartoon: The cartoon connector data dict with ``img_bytes``.

    Returns:
        Raw ESC/P byte stream ready to send to the printer.
    """
    transport = MemoryTransport()

    with Printer(transport) as p:
        p.set_page_length_lines(PAGE_LINES)
        p.set_pitch(CPI)

        lines = text.split("\n")

        # Find the comic region
        comic_region = None
        img_bytes = None
        if cartoon and cartoon.get("img_bytes"):
            comic_region = _find_comic_region(lines)
            if comic_region is not None:
                img_bytes = cartoon["img_bytes"]

        # Track state for multi-line formatting
        in_editor_box = False
        masthead_done = False
        masthead_line = 0  # counts lines within the masthead (0-5)

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # ── Comic region: replace with bit-image ──
            if comic_region and i == comic_region[0] and img_bytes:
                _print_comic(p, img_bytes)
                i = comic_region[1]
                continue

            # ── Masthead (first 6 lines) ──
            if not masthead_done:
                if masthead_line == 0 and _RULE_EQUALS.match(stripped):
                    # Top === rule: print with double-strike for a thick line
                    with p.double_strike():
                        p.writeln(line)
                elif masthead_line == 1 and _MASTHEAD_TITLE.search(stripped):
                    # Title line: double-width + double-height + emphasized
                    centered = _center_for_double_width(stripped, PAGE_WIDTH)
                    p.raw(codes.DOUBLE_WIDTH_ON)
                    p.raw(codes.DOUBLE_HEIGHT_ON)
                    p.raw(codes.EMPHASIZED_ON)
                    p.write(centered)
                    p.raw(codes.EMPHASIZED_OFF)
                    p.raw(codes.DOUBLE_HEIGHT_OFF)
                    p.raw(codes.DOUBLE_WIDTH_OFF)
                    p.line_feed()
                elif masthead_line == 2:
                    # Subtitle: outline style
                    with p.char_style(1):
                        p.writeln(line)
                elif masthead_line == 5 and _RULE_EQUALS.match(stripped):
                    # Bottom === rule: double-strike
                    with p.double_strike():
                        p.writeln(line)
                    masthead_done = True
                else:
                    p.writeln(line)
                masthead_line += 1
                i += 1
                continue

            # ── Section rule lines: --[ TITLE ]--- ──
            if _SECTION_RULE.match(stripped):
                with p.bold():
                    p.writeln(line)
                i += 1
                continue

            # ── Seismic banner ──
            if _SEISMIC.search(stripped):
                with p.bold():
                    with p.double_strike():
                        p.writeln(line)
                i += 1
                continue

            # ── Editor's box ──
            if _EDITOR_BOX.search(line):
                in_editor_box = True

            if in_editor_box:
                with p.double_strike():
                    p.writeln(line)
                if "└" in line:
                    in_editor_box = False
                i += 1
                continue

            # ── Tear line ──
            if "T E A R   H E R E" in line:
                with p.bold():
                    p.writeln(line)
                i += 1
                continue

            # ── Default: plain text ──
            p.writeln(line)
            i += 1

        p.form_feed()

    return transport.getvalue()


def annotate_v2_html(text: str) -> str:
    """Return HTML-escaped text with <span> annotations showing v2 effects.

    This is used for the web preview — each line that would receive ESC/P
    formatting gets wrapped in a coloured span to visualise the effect.
    """
    import html

    lines = text.split("\n")
    out: list[str] = []

    masthead_done = False
    masthead_line = 0
    in_editor_box = False

    for line in lines:
        stripped = line.strip()
        escaped = html.escape(line)

        if not masthead_done:
            if masthead_line == 0 and _RULE_EQUALS.match(stripped):
                out.append(f'<span class="eff-ds">{escaped}</span>')
            elif masthead_line == 1 and _MASTHEAD_TITLE.search(stripped):
                out.append(f'<span class="eff-dw eff-dh eff-em">{escaped}</span>')
            elif masthead_line == 2:
                out.append(f'<span class="eff-ol">{escaped}</span>')
            elif masthead_line == 5 and _RULE_EQUALS.match(stripped):
                out.append(f'<span class="eff-ds">{escaped}</span>')
                masthead_done = True
            else:
                out.append(escaped)
            masthead_line += 1
            continue

        if _SECTION_RULE.match(stripped):
            out.append(f'<span class="eff-em">{escaped}</span>')
            continue

        if _SEISMIC.search(stripped):
            out.append(f'<span class="eff-em eff-ds">{escaped}</span>')
            continue

        if _EDITOR_BOX.search(line):
            in_editor_box = True

        if in_editor_box:
            out.append(f'<span class="eff-ds">{escaped}</span>')
            if "└" in line:
                in_editor_box = False
            continue

        if "T E A R   H E R E" in line:
            out.append(f'<span class="eff-em">{escaped}</span>')
            continue

        out.append(escaped)

    return "\n".join(out)


def _print_comic(p: Printer, img_bytes: bytes) -> None:
    """Print the xkcd comic as a 1-bit image using ESC/P bit-image mode."""
    strips = list(png_to_strips(img_bytes, width_dots=IMAGE_WIDTH_DOTS))

    p.set_line_spacing(STRIP_LINE_SPACING)

    for strip in strips:
        p.bit_image(strip, mode=1)
        p.line_feed()

    p.reset_line_spacing()
