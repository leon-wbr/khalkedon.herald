import pytest

from typesetter.page import Page, PageOverflow


class TestPage:
    def test_new_page_is_empty(self):
        p = Page(width=20, height=10)
        assert p.remaining == 10
        assert not p.is_full

    def test_add_lines(self):
        p = Page(width=10, height=5)
        p.add("a" * 10)
        p.add("b" * 10)
        assert p.remaining == 3

    def test_add_multiple_lines_at_once(self):
        p = Page(width=10, height=5)
        p.add("a" * 10, "b" * 10, "c" * 10)
        assert p.remaining == 2

    def test_render_pads_to_height(self):
        p = Page(width=5, height=4)
        p.add("hello")
        output = p.render()
        lines = output.split("\n")
        assert len(lines) == 4
        assert lines[0] == "hello"
        assert lines[1] == "     "
        assert lines[3] == "     "

    def test_render_full_page(self):
        p = Page(width=3, height=3)
        p.add("aaa", "bbb", "ccc")
        output = p.render()
        lines = output.split("\n")
        assert len(lines) == 3
        assert lines == ["aaa", "bbb", "ccc"]

    def test_overflow_raises(self):
        p = Page(width=5, height=2)
        p.add("aaaaa", "bbbbb")
        with pytest.raises(PageOverflow):
            p.add("ccccc")

    def test_wrong_width_raises(self):
        p = Page(width=10, height=5)
        with pytest.raises(ValueError, match="width"):
            p.add("too short")

    def test_is_full(self):
        p = Page(width=3, height=2)
        p.add("aaa", "bbb")
        assert p.is_full
        assert p.remaining == 0

    def test_default_dimensions(self):
        p = Page()
        assert p.remaining == 66
