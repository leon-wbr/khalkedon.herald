"""Higher-level layout composers built on primitives."""

from typesetter.primitives import blank, pad, rule, wrap


def justify3(left: str, center: str, right: str, width: int) -> str:
    """Place three strings on one line: left-aligned, centered, right-aligned.

    If the combined text overflows, parts are truncated from the center first,
    then right, then left.
    """
    total = len(left) + len(center) + len(right)
    if total > width:
        avail = width - len(left) - len(right)
        if avail >= 0:
            center = center[:avail]
        else:
            center = ""
            avail = width - len(left)
            if avail >= 0:
                right = right[:avail]
            else:
                right = ""
                left = left[:width]

    left_part = left
    right_part = right
    center_space = width - len(left_part) - len(right_part)
    if center:
        gap = center_space - len(center)
        left_gap = gap // 2
        right_gap = gap - left_gap
        return left_part + " " * left_gap + center + " " * right_gap + right_part
    else:
        return left_part + " " * center_space + right_part


def columns(
    blocks: list[list[str]], widths: list[int], gutter: int = 2
) -> list[str]:
    """Place blocks side by side with a gutter between them.

    Each block is a ``list[str]``. Each line in a block must be exactly the
    width declared in *widths*. Shorter blocks are padded with blank lines to
    match the tallest.

    Raises ``ValueError`` if any line doesn't match its declared width.
    """
    if len(blocks) != len(widths):
        raise ValueError("blocks and widths must have the same length")

    for i, (block, w) in enumerate(zip(blocks, widths)):
        for j, line in enumerate(block):
            if len(line) != w:
                raise ValueError(
                    f"Block {i} line {j} is {len(line)} chars, expected {w}"
                )

    max_height = max((len(b) for b in blocks), default=0)
    padded = []
    for block, w in zip(blocks, widths):
        extended = list(block) + [blank(w)] * (max_height - len(block))
        padded.append(extended)

    gutter_str = " " * gutter
    result = []
    for row_idx in range(max_height):
        parts = [padded[col][row_idx] for col in range(len(blocks))]
        result.append(gutter_str.join(parts))

    return result


def box(
    lines: list[str], width: int, title: str | None = None
) -> list[str]:
    """Wrap *lines* in a box-drawing border at exactly *width* chars.

    Inner usable width is ``width - 4`` (border char + space padding each side).
    Lines wider than the inner width are re-wrapped.
    """
    inner = width - 4
    if inner < 1:
        raise ValueError(f"width must be at least 5, got {width}")

    wrapped: list[str] = []
    for line in lines:
        text = line.rstrip()
        if len(text) <= inner:
            wrapped.append(pad(text, inner))
        else:
            wrapped.extend(wrap(text, inner))

    if title:
        t = f" {title[:inner - 2]} "
        top = "┌" + t + "─" * (width - 2 - len(t)) + "┐"
    else:
        top = "┌" + "─" * (width - 2) + "┐"

    bottom = "└" + "─" * (width - 2) + "┘"

    body = [f"│ {pad(line, inner)} │" for line in wrapped]

    return [top] + body + [bottom]


def banner(text: str, width: int) -> list[str]:
    """Full-width emphasized block — a bordered, centered text banner."""
    top = rule(width, char="═")
    content = pad(text, width, align="center")
    bottom = rule(width, char="═")
    return [top, blank(width), content, blank(width), bottom]


def section_header(title: str, width: int) -> list[str]:
    """Section divider: a blank line, the title, and a rule beneath it."""
    return [
        blank(width),
        pad(title, width),
        rule(width),
    ]
