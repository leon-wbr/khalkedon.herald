"""Tests for bit-image ESC/P commands and Printer methods."""

from microline import Printer, MemoryTransport
from microline.codes import bit_image, line_spacing_216, LINE_SPACING_RESET


class TestBitImageCommand:
    def test_header_format(self):
        columns = b"\xff\x00\xff"
        result = bit_image(1, columns)

        # ESC * mode nL nH data
        # Standard Epson: nL + nH * 256 = column count
        assert result[:2] == b"\x1b\x2a"
        assert result[2] == 1  # mode
        assert result[3] == 3  # nL = 3 & 0xFF
        assert result[4] == 0  # nH = 3 >> 8
        assert result[5:] == columns

    def test_large_column_count(self):
        # 960 columns (typical full-width at 120 dpi)
        # Standard Epson encoding: nL + nH * 256: 960 = 192 + 3*256
        columns = bytes(960)
        result = bit_image(1, columns)

        assert result[3] == 192  # nL = 960 & 0xFF
        assert result[4] == 3    # nH = 960 >> 8
        assert len(result) == 5 + 960

    def test_single_density_mode(self):
        result = bit_image(0, b"\xaa")
        assert result[2] == 0


class TestLineSpacing:
    def test_line_spacing_216(self):
        result = line_spacing_216(24)
        assert result == b"\x1b\x33\x18"  # 0x18 = 24

    def test_reset_constant(self):
        assert LINE_SPACING_RESET == b"\x1b\x32"


class TestPrinterBitImage:
    def test_bit_image_method(self):
        transport = MemoryTransport()
        with Printer(transport) as p:
            p.bit_image(b"\xff\x00", mode=1)

        data = transport.getvalue()
        # Should contain the ESC * sequence somewhere after the init
        assert b"\x1b\x2a\x01\x02\x00\xff\x00" in data

    def test_line_spacing_methods(self):
        transport = MemoryTransport()
        with Printer(transport) as p:
            p.set_line_spacing(24)
            p.reset_line_spacing()

        data = transport.getvalue()
        assert b"\x1b\x33\x18" in data
        assert b"\x1b\x32" in data
