"""Pure layout primitives for fixed-width text pages.

Every function returns strings padded to exactly the requested width.
"""
import textwrap


def blank(width: int) -> str:
    """Return a single line of spaces, exactly *width* chars."""
    return " " * width


def pad(text: str, width: int, align: str = "left") -> str:
    """Fit *text* into exactly *width* chars. Truncates if too long.

    *align*: ``"left"``, ``"right"``, or ``"center"``.
    """
    text = text[:width]
    if align == "right":
        return text.rjust(width)
    if align == "center":
        return text.center(width)
    return text.ljust(width)


def rule(width: int, char: str = "─") -> str:
    """Horizontal rule of *char* repeated to exactly *width*."""
    return (char * width)[:width]


def wrap(text: str, width: int) -> list[str]:
    """Word-wrap *text* to *width*. Every returned line is exactly *width* chars.

    Words longer than *width* are force-split. An empty input returns one blank
    line.
    """
    if not text.strip():
        return [blank(width)]
    raw_lines = textwrap.wrap(text, width=width, break_long_words=True, break_on_hyphens=False)
    return [pad(line, width) for line in raw_lines]


def bar(value: float, max_val: float, width: int) -> str:
    """ASCII gauge bar ``[███░░░]`` fitted to exactly *width* chars.

    The bar has ``[`` and ``]`` brackets; the inner area is ``width - 2``.
    """
    inner = width - 2
    ratio = max(0.0, min(1.0, value / max_val)) if max_val else 0.0
    filled = round(inner * ratio)
    return "[" + "█" * filled + "░" * (inner - filled) + "]"
