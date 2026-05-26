import pytest

from microline.encoding import encode, code_page_command, CODEC_TO_ESCP


class TestEncode:
    def test_ascii_text(self):
        assert encode("hello") == b"hello"

    def test_turkish_c_cedilla(self):
        assert encode("\u00e7") == b"\x87"
        assert encode("\u00c7") == b"\x80"

    def test_turkish_g_breve(self):
        assert encode("\u011f") == b"\xa7"
        assert encode("\u011e") == b"\xa6"

    def test_turkish_dotless_i(self):
        assert encode("\u0131") == b"\x8d"
        assert encode("\u0130") == b"\x98"

    def test_turkish_o_umlaut(self):
        assert encode("\u00f6") == b"\x94"
        assert encode("\u00d6") == b"\x99"

    def test_turkish_s_cedilla(self):
        assert encode("\u015f") == b"\x9f"
        assert encode("\u015e") == b"\x9e"

    def test_turkish_u_umlaut(self):
        assert encode("\u00fc") == b"\x81"
        assert encode("\u00dc") == b"\x9a"

    def test_full_turkish_line(self):
        text = "\u00e7\u00c7\u011f\u011e\u0131\u0130\u00f6\u00d6\u015f\u015e\u00fc\u00dc"
        expected = b"\x87\x80\xa7\xa6\x8d\x98\x94\x99\x9f\x9e\x81\x9a"
        assert encode(text) == expected

    def test_unencodable_raises(self):
        with pytest.raises(UnicodeEncodeError):
            encode("\u65e5\u672c\u8a9e")


class TestCodePageCommand:
    def test_cp857_command(self):
        cmd = code_page_command("cp857")
        # ESC t 1 + ESC R 57 — select Epson Graphics table, then Turkey 857
        assert cmd == b"\x1b\x74\x01\x1b\x52\x39"

    def test_unknown_code_page_raises(self):
        with pytest.raises(ValueError, match="not supported"):
            code_page_command("cp12345")


class TestCodecMapping:
    def test_cp857_is_mapped(self):
        assert "cp857" in CODEC_TO_ESCP
        assert CODEC_TO_ESCP["cp857"] == 57  # ESC R 57 = Turkey 857

    def test_cp437_is_mapped(self):
        assert "cp437" in CODEC_TO_ESCP
        assert CODEC_TO_ESCP["cp437"] == 0  # ESC R 0 = American ASCII
