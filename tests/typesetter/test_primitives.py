from typesetter.primitives import blank


class TestBlank:
    def test_returns_spaces_of_exact_width(self):
        result = blank(96)
        assert result == " " * 96
        assert len(result) == 96

    def test_width_10(self):
        result = blank(10)
        assert result == " " * 10
        assert len(result) == 10


from typesetter.primitives import pad


class TestPad:
    def test_left_align(self):
        result = pad("hello", 10, "left")
        assert result == "hello     "
        assert len(result) == 10

    def test_right_align(self):
        result = pad("hello", 10, "right")
        assert result == "     hello"
        assert len(result) == 10

    def test_center_align(self):
        result = pad("hello", 11, "center")
        assert result == "   hello   "
        assert len(result) == 11

    def test_default_is_left(self):
        result = pad("hi", 5)
        assert result == "hi   "

    def test_truncates_when_too_long(self):
        result = pad("hello world", 5, "left")
        assert result == "hello"
        assert len(result) == 5

    def test_empty_string(self):
        result = pad("", 8)
        assert result == "        "
        assert len(result) == 8


from typesetter.primitives import rule


class TestRule:
    def test_default_char(self):
        result = rule(20)
        assert result == "─" * 20
        assert len(result) == 20

    def test_custom_char(self):
        result = rule(10, char="=")
        assert result == "=" * 10
        assert len(result) == 10

    def test_exact_width(self):
        result = rule(96)
        assert len(result) == 96


from typesetter.primitives import wrap


class TestWrap:
    def test_short_text_single_line(self):
        result = wrap("hello", 20)
        assert len(result) == 1
        assert result[0] == "hello" + " " * 15
        assert len(result[0]) == 20

    def test_wraps_at_word_boundary(self):
        result = wrap("hello world", 8)
        assert result[0] == "hello   "
        assert result[1] == "world   "
        assert all(len(line) == 8 for line in result)

    def test_long_word_force_split(self):
        result = wrap("abcdefghij", 5)
        assert result[0] == "abcde"
        assert result[1] == "fghij"
        assert all(len(line) == 5 for line in result)

    def test_empty_string(self):
        result = wrap("", 10)
        assert result == [" " * 10]

    def test_exact_width_no_wrap(self):
        result = wrap("12345", 5)
        assert result == ["12345"]

    def test_all_lines_exact_width(self):
        text = "The quick brown fox jumps over the lazy dog"
        result = wrap(text, 15)
        assert all(len(line) == 15 for line in result)

    def test_preserves_words(self):
        result = wrap("one two three", 10)
        assert result[0].rstrip() == "one two"
        assert result[1].rstrip() == "three"


from typesetter.primitives import bar


class TestBar:
    def test_half_full(self):
        result = bar(50.0, 100.0, 20)
        assert len(result) == 20
        assert result.startswith("[")
        assert result.endswith("]")

    def test_full(self):
        result = bar(100.0, 100.0, 12)
        assert len(result) == 12
        assert result == "[" + "█" * 10 + "]"

    def test_empty(self):
        result = bar(0.0, 100.0, 12)
        assert len(result) == 12
        assert result == "[" + "░" * 10 + "]"

    def test_exact_width(self):
        result = bar(33.0, 100.0, 96)
        assert len(result) == 96

    def test_clamps_above_max(self):
        result = bar(200.0, 100.0, 12)
        assert result == "[" + "█" * 10 + "]"
