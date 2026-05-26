"""Fixed-size text page with width and height invariants."""

from typesetter.primitives import blank


class PageOverflow(Exception):
    """Raised when content exceeds the page height."""


class Page:
    """A fixed-size canvas of text lines.

    Every line is exactly *width* characters. The page holds at most *height*
    lines; ``render()`` pads with blanks to exactly *height*.
    """

    def __init__(self, width: int = 96, height: int = 66) -> None:
        self.width = width
        self.height = height
        self._lines: list[str] = []

    def add(self, *lines: str) -> None:
        """Append lines. Each must be exactly *width* chars.

        Raises ``ValueError`` on wrong width, ``PageOverflow`` if the page
        would exceed *height*.
        """
        for line in lines:
            if len(line) != self.width:
                raise ValueError(
                    f"Line width {len(line)} != page width {self.width}: "
                    f"{line!r:.40}"
                )
            if len(self._lines) >= self.height:
                raise PageOverflow(
                    f"Page full ({self.height} lines); cannot add more"
                )
            self._lines.append(line)

    @property
    def remaining(self) -> int:
        """Number of lines still available."""
        return self.height - len(self._lines)

    @property
    def is_full(self) -> bool:
        return len(self._lines) >= self.height

    def render(self) -> str:
        """Return the page as a string, padded to exactly *height* lines."""
        padding = [blank(self.width)] * (self.height - len(self._lines))
        return "\n".join(self._lines + padding)
