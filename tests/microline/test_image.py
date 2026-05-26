"""Tests for microline.image — PNG to 8-pin column strip conversion."""

import io
import struct

import pytest
from PIL import Image

from microline.image import png_to_strips


def _make_png(width: int, height: int, pixel_value: int = 0) -> bytes:
    """Create a solid-colour PNG in memory."""
    img = Image.new("L", (width, height), pixel_value)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_checkerboard_png(width: int, height: int) -> bytes:
    """Create an 8×8 checkerboard PNG (black/white pixels)."""
    img = Image.new("1", (width, height), 1)  # white background
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            if (x + y) % 2 == 0:
                pixels[x, y] = 0  # black
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestPngToStrips:
    def test_solid_black_produces_all_ff_bytes(self):
        # 8px tall, 4px wide → 1 strip, 4 columns, all pins firing
        png = _make_png(4, 8, pixel_value=0)
        strips = list(png_to_strips(png, width_dots=4, dither=False, threshold=128))

        assert len(strips) == 1
        assert strips[0] == b"\xff\xff\xff\xff"

    def test_solid_white_produces_all_zero_bytes(self):
        png = _make_png(4, 8, pixel_value=255)
        strips = list(png_to_strips(png, width_dots=4, dither=False, threshold=128))

        assert len(strips) == 1
        assert strips[0] == b"\x00\x00\x00\x00"

    def test_height_padded_to_multiple_of_8(self):
        # 4px tall → padded to 8 → 1 strip
        png = _make_png(4, 4, pixel_value=0)
        strips = list(png_to_strips(png, width_dots=4, dither=False))

        assert len(strips) == 1
        # Top 4 pins fire (0b11110000 = 0xF0)
        assert all(b == 0xF0 for b in strips[0])

    def test_multiple_strips_for_tall_image(self):
        # 16px tall → 2 strips
        png = _make_png(2, 16, pixel_value=0)
        strips = list(png_to_strips(png, width_dots=2, dither=False))

        assert len(strips) == 2
        assert strips[0] == b"\xff\xff"
        assert strips[1] == b"\xff\xff"

    def test_strip_width_matches_target(self):
        # 10×8 scaled to 20 dots wide → height scales to 16 → 2 strips
        png = _make_png(10, 8, pixel_value=0)
        strips = list(png_to_strips(png, width_dots=20, dither=False))

        assert all(len(s) == 20 for s in strips)

    def test_dither_produces_strips(self):
        # Smoke test: dithering doesn't crash, produces correct dimensions
        png = _make_png(16, 16, pixel_value=128)
        strips = list(png_to_strips(png, width_dots=16))

        assert len(strips) == 2
        assert all(len(s) == 16 for s in strips)
