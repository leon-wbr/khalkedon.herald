"""Convert images to 8-pin column strips for ESC/P 9-pin bit-image printing."""

from __future__ import annotations

import io
from typing import Iterator

from PIL import Image


def png_to_strips(
    data: bytes,
    width_dots: int = 960,
    *,
    threshold: int = 128,
    dither: bool = True,
) -> Iterator[bytes]:
    """Convert PNG image bytes to horizontal strips of 8-pin column data.

    Each yielded ``bytes`` object is one strip (one pass of the print head):
    one byte per horizontal dot column, 8 vertical pins per byte, MSB = top.

    Args:
        data: Raw PNG (or any Pillow-supported format) bytes.
        width_dots: Target width in dots. At 120 dpi (double density) on an
            OKI ML-1120, 960 dots ≈ 8 inches.
        threshold: Luminance threshold for 1-bit conversion when *dither*
            is False. Pixels darker than this become ink (pin fires).
        dither: Use Floyd-Steinberg dithering (default True). Produces
            much better results for photographs and gradients.

    Yields:
        One ``bytes`` object per 8-row strip, each of length *width_dots*.
    """
    img = Image.open(io.BytesIO(data))

    # Scale to target width, preserving aspect ratio
    orig_w, orig_h = img.size
    scale = width_dots / orig_w
    new_h = max(1, round(orig_h * scale))
    img = img.resize((width_dots, new_h), Image.LANCZOS)

    # Convert to 1-bit
    if dither:
        img = img.convert("L").convert("1")  # Floyd-Steinberg via Pillow
    else:
        img = img.convert("L").point(lambda p: 0 if p < threshold else 255, mode="1")

    pixels = img.load()
    w, h = img.size

    # Pad height to a multiple of 8
    strip_rows = 8
    padded_h = ((h + strip_rows - 1) // strip_rows) * strip_rows

    for y_start in range(0, padded_h, strip_rows):
        strip = bytearray(w)
        for x in range(w):
            byte = 0
            for pin in range(strip_rows):
                y = y_start + pin
                if y < h and pixels[x, y] == 0:  # 0 = black in mode "1"
                    byte |= 0x80 >> pin
            strip[x] = byte
        yield bytes(strip)
