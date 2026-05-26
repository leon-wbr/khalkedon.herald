from typesetter.compose import justify3
from typesetter.compose import columns
from typesetter.compose import box
from typesetter.compose import banner, section_header
import pytest


class TestJustify3:
    def test_three_parts_fit(self):
        result = justify3("LEFT", "CENTER", "RIGHT", 30)
        assert len(result) == 30
        assert result.startswith("LEFT")
        assert result.endswith("RIGHT")
        assert "CENTER" in result

    def test_exact_width(self):
        result = justify3("A", "B", "C", 96)
        assert len(result) == 96

    def test_empty_parts(self):
        result = justify3("", "middle", "", 20)
        assert len(result) == 20
        assert "middle" in result

    def test_truncates_when_too_long(self):
        result = justify3("long left part", "long center", "long right part", 20)
        assert len(result) == 20


class TestColumns:
    def test_two_equal_columns(self):
        left = ["aaaa", "bbbb"]
        right = ["cccc", "dddd"]
        result = columns([left, right], widths=[4, 4], gutter=2)
        assert len(result) == 2
        assert all(len(line) == 10 for line in result)
        assert result[0] == "aaaa  cccc"
        assert result[1] == "bbbb  dddd"

    def test_unequal_heights_pads_shorter(self):
        left = ["aaa", "bbb", "ccc"]
        right = ["ddd"]
        result = columns([left, right], widths=[3, 3], gutter=2)
        assert len(result) == 3
        assert result[2] == "ccc     "

    def test_three_columns(self):
        a = ["aa"]
        b = ["bb"]
        c = ["cc"]
        result = columns([a, b, c], widths=[2, 2, 2], gutter=1)
        assert len(result) == 1
        assert result[0] == "aa bb cc"
        assert len(result[0]) == 8

    def test_width_mismatch_raises(self):
        with pytest.raises(ValueError):
            columns([["too long line"]], widths=[5], gutter=0)

    def test_all_lines_exact_total_width(self):
        a = ["hello     "]  # 10 chars
        b = ["world     "]  # 10 chars
        result = columns([a, b], widths=[10, 10], gutter=2)
        assert all(len(line) == 22 for line in result)


class TestBox:
    def test_simple_box(self):
        content = ["hello"]
        result = box(content, width=20)
        assert len(result) == 3
        assert all(len(line) == 20 for line in result)
        assert result[0][0] == "┌"
        assert result[0][-1] == "┐"
        assert result[-1][0] == "└"
        assert result[-1][-1] == "┘"

    def test_content_padded_to_inner_width(self):
        content = ["hi"]
        result = box(content, width=20)
        assert result[1].startswith("│ ")
        assert result[1].endswith(" │")
        assert len(result[1]) == 20

    def test_with_title(self):
        content = ["body"]
        result = box(content, width=30, title="My Title")
        assert "My Title" in result[0]
        assert all(len(line) == 30 for line in result)

    def test_wraps_long_content(self):
        content = ["a" * 100]
        result = box(content, width=20)
        assert all(len(line) == 20 for line in result)
        assert len(result) > 3

    def test_multiple_lines(self):
        content = ["line one", "line two", "line three"]
        result = box(content, width=30)
        assert len(result) == 5
        assert all(len(line) == 30 for line in result)


class TestBanner:
    def test_banner_contains_text(self):
        result = banner("BREAKING NEWS", 40)
        assert any("BREAKING NEWS" in line for line in result)
        assert all(len(line) == 40 for line in result)

    def test_banner_has_borders(self):
        result = banner("ALERT", 30)
        assert len(result) >= 3

    def test_exact_width(self):
        result = banner("test", 96)
        assert all(len(line) == 96 for line in result)


class TestSectionHeader:
    def test_contains_title(self):
        result = section_header("DISPATCHES", 40)
        assert any("DISPATCHES" in line for line in result)
        assert all(len(line) == 40 for line in result)

    def test_has_rule(self):
        result = section_header("NEWS", 30)
        assert len(result) >= 1

    def test_exact_width(self):
        result = section_header("TEST", 96)
        assert all(len(line) == 96 for line in result)
