"""Tests for herald.render_escp — ESC/P page rendering."""

import io

import pytest
from PIL import Image

from herald.render_escp import render_escp, _find_comic_region


def _make_png(width: int, height: int, colour: int = 0) -> bytes:
    img = Image.new("L", (width, height), colour)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


SAMPLE_PAGE = """\
================================================================
Hello world
================================================================
+--------------------------------------------------------------+
|                                                              |
|                    (bit-image on paper)                       |
|                                                              |
+--------------------------------------------------------------+
Footer line
""".strip()


class TestFindComicRegion:
    def test_finds_placeholder_box(self):
        lines = SAMPLE_PAGE.split("\n")
        region = _find_comic_region(lines)

        assert region is not None
        start, end = region
        assert "(bit-image on paper)" in lines[start + 2]
        assert lines[start].strip().startswith("+--")
        assert lines[end - 1].strip().startswith("+--")

    def test_returns_none_when_no_placeholder(self):
        lines = ["Hello", "World", "No comic here"]
        assert _find_comic_region(lines) is None


class TestRenderEscp:
    def test_produces_bytes(self):
        result = render_escp("Hello\nWorld\n", cartoon=None)
        assert isinstance(result, bytes)
        assert len(result) > 0

    def test_contains_init_and_form_feed(self):
        result = render_escp("Hello\n")

        assert b"\x1b\x40" in result  # ESC @ reset
        assert result[-1:] == b"\x0c"  # form feed at end

    def test_text_is_encoded(self):
        result = render_escp("Test line\n")
        # cp857-encoded "Test line" should appear in the output
        assert b"Test line" in result

    def test_with_comic_replaces_placeholder(self):
        png = _make_png(16, 16, colour=0)
        cartoon = {"img_bytes": png, "title": "test"}

        result = render_escp(SAMPLE_PAGE, cartoon=cartoon)

        # The placeholder text should NOT appear in the output
        assert b"(bit-image on paper)" not in result
        # But the surrounding text should
        assert b"Hello world" in result
        assert b"Footer line" in result
        # Should contain bit-image command (ESC *)
        assert b"\x1b\x2a" in result

    def test_without_comic_prints_placeholder_as_text(self):
        result = render_escp(SAMPLE_PAGE, cartoon=None)

        # Placeholder printed as regular text
        assert b"(bit-image on paper)" in result
        # No bit-image commands
        count = result.count(b"\x1b\x2a")
        assert count == 0
