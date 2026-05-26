from microline import codes


class TestControlCodes:
    def test_reset(self):
        assert codes.RESET == b"\x1b\x40"  # ESC @

    def test_bold(self):
        assert codes.BOLD_ON == b"\x1b\x45"   # ESC E
        assert codes.BOLD_OFF == b"\x1b\x46"  # ESC F

    def test_underline(self):
        assert codes.UNDERLINE_ON == b"\x1b\x2d\x01"   # ESC - 1
        assert codes.UNDERLINE_OFF == b"\x1b\x2d\x00"  # ESC - 0

    def test_condensed(self):
        assert codes.CONDENSED_ON == b"\x0f"   # SI
        assert codes.CONDENSED_OFF == b"\x12"  # DC2

    def test_double_width(self):
        assert codes.DOUBLE_WIDTH_ON == b"\x1b\x57\x01"   # ESC W 1
        assert codes.DOUBLE_WIDTH_OFF == b"\x1b\x57\x00"  # ESC W 0

    def test_double_height(self):
        assert codes.DOUBLE_HEIGHT_ON == b"\x1b\x77\x01"   # ESC w 1
        assert codes.DOUBLE_HEIGHT_OFF == b"\x1b\x77\x00"  # ESC w 0

    def test_pitch(self):
        assert codes.PITCH_10 == b"\x1b\x50"  # ESC P
        assert codes.PITCH_12 == b"\x1b\x4d"  # ESC M

    def test_line_feed(self):
        assert codes.LINE_FEED == b"\x0a"  # LF

    def test_form_feed(self):
        assert codes.FORM_FEED == b"\x0c"  # FF

    def test_code_page_select(self):
        assert codes.CODE_PAGE_SELECT == b"\x1b\x74\x01"  # ESC t 1

    def test_foreign_char_set(self):
        # ESC R 57 — select Turkey 857
        assert codes.foreign_char_set(57) == b"\x1b\x52\x39"


class TestCodeHelpers:
    def test_page_length_lines(self):
        assert codes.page_length_lines(66) == b"\x1b\x43\x42"  # ESC C 66

    def test_page_length_inches(self):
        assert codes.page_length_inches(11) == b"\x1b\x43\x00\x0b"  # ESC C 0 11

    def test_foreign_char_set_multilingual(self):
        # ESC R 26 — select Multilingual 850
        assert codes.foreign_char_set(26) == b"\x1b\x52\x1a"

    def test_bit_image_column_encoding(self):
        # Standard Epson encoding: nL + nH * 256
        data = bytes(960)
        result = codes.bit_image(1, data)
        # 960 = 192 + 3*256, so nL=192 (0xC0), nH=3
        assert result[2] == 1     # mode
        assert result[3] == 192   # nL = 960 & 0xFF
        assert result[4] == 3     # nH = 960 >> 8
