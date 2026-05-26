from microline.printer import Printer
from microline.transport import MemoryTransport
from microline import codes
from microline.encoding import code_page_command


def _init_bytes(code_page: str = "cp857") -> bytes:
    return codes.RESET + code_page_command(code_page)


def _after_init(t: MemoryTransport, code_page: str = "cp857") -> bytes:
    init = _init_bytes(code_page)
    return t.getvalue()[len(init):]


class TestPrinterInit:
    def test_context_manager_sends_reset_and_code_page(self):
        t = MemoryTransport()
        expected_init = _init_bytes()
        with Printer(t):
            pass
        output = t.getvalue()
        assert output[:len(expected_init)] == expected_init

    def test_custom_code_page(self):
        t = MemoryTransport()
        expected_init = _init_bytes("cp437")
        with Printer(t, code_page="cp437"):
            pass
        output = t.getvalue()
        assert output[:len(expected_init)] == expected_init


class TestPrinterText:
    def test_write_ascii(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.write("hello")
        assert t.getvalue() == _init_bytes() + b"hello"

    def test_writeln_appends_line_feed(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.writeln("hello")
        assert t.getvalue() == _init_bytes() + b"hello" + codes.LINE_FEED

    def test_write_turkish(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.write("\u00e7\u011f\u0131\u015f\u00f6\u00fc")
        assert t.getvalue() == _init_bytes() + b"\x87\xa7\x8d\x9f\x94\x81"

    def test_raw_passthrough(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.raw(b"\x1b\x40")
        assert t.getvalue() == _init_bytes() + b"\x1b\x40"


class TestPrinterStyles:
    def test_bold(self):
        t = MemoryTransport()
        with Printer(t) as p:
            with p.bold():
                p.write("X")
        assert _after_init(t) == codes.BOLD_ON + b"X" + codes.BOLD_OFF

    def test_underline(self):
        t = MemoryTransport()
        with Printer(t) as p:
            with p.underline():
                p.write("X")
        assert _after_init(t) == codes.UNDERLINE_ON + b"X" + codes.UNDERLINE_OFF

    def test_condensed(self):
        t = MemoryTransport()
        with Printer(t) as p:
            with p.condensed():
                p.write("X")
        assert _after_init(t) == codes.CONDENSED_ON + b"X" + codes.CONDENSED_OFF

    def test_double_width(self):
        t = MemoryTransport()
        with Printer(t) as p:
            with p.double_width():
                p.write("X")
        assert _after_init(t) == codes.DOUBLE_WIDTH_ON + b"X" + codes.DOUBLE_WIDTH_OFF

    def test_double_height(self):
        t = MemoryTransport()
        with Printer(t) as p:
            with p.double_height():
                p.write("X")
        assert _after_init(t) == codes.DOUBLE_HEIGHT_ON + b"X" + codes.DOUBLE_HEIGHT_OFF


class TestPrinterPitch:
    def test_pitch_10(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.set_pitch(10)
        assert _after_init(t) == codes.PITCH_10 + codes.CONDENSED_OFF

    def test_pitch_12(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.set_pitch(12)
        assert _after_init(t) == codes.PITCH_12 + codes.CONDENSED_OFF

    def test_pitch_17(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.set_pitch(17)
        assert _after_init(t) == codes.PITCH_10 + codes.CONDENSED_ON


class TestPrinterPageControl:
    def test_line_feed(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.line_feed()
        assert _after_init(t) == codes.LINE_FEED

    def test_form_feed(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.form_feed()
        assert _after_init(t) == codes.FORM_FEED

    def test_page_length_lines(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.set_page_length_lines(66)
        assert _after_init(t) == codes.page_length_lines(66)

    def test_page_length_inches(self):
        t = MemoryTransport()
        with Printer(t) as p:
            p.set_page_length_inches(11)
        assert _after_init(t) == codes.page_length_inches(11)
