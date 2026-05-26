"""Tests for the two-pass layout primitives: Section and filler pool."""

from __future__ import annotations

from herald.compose import Section, filler_block, FILLER_POOL, PAGE_WIDTH


class TestSection:
    def test_section_has_required_fields(self):
        s = Section(
            name="test",
            lines=["x" * PAGE_WIDTH],
            priority=1,
            stretch=None,
        )
        assert s.name == "test"
        assert s.priority == 1
        assert s.stretch is None
        assert len(s.lines) == 1

    def test_section_with_stretch_callback(self):
        def grow(target: int) -> list[str]:
            return ["x" * PAGE_WIDTH] * target

        s = Section(
            name="test",
            lines=["x" * PAGE_WIDTH] * 3,
            priority=1,
            stretch=grow,
        )
        new_lines = s.stretch(5)
        assert len(new_lines) == 5


class TestFillerBlock:
    def test_filler_block_returns_exact_height(self):
        for height in range(3, 15):
            lines = filler_block(PAGE_WIDTH, height)
            assert len(lines) == height, f"Expected {height} lines, got {len(lines)}"

    def test_filler_block_lines_are_exact_width(self):
        lines = filler_block(PAGE_WIDTH, 5)
        for i, line in enumerate(lines):
            assert len(line) == PAGE_WIDTH, f"Line {i} is {len(line)} chars"

    def test_filler_pool_is_not_empty(self):
        assert len(FILLER_POOL) >= 3
