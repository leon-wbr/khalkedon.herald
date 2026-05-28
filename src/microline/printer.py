"""Printer — the main public API for driving an ESC/P dot matrix printer."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator, Literal

from microline import codes
from microline.encoding import encode, code_page_command
from microline.transport import Transport


class Printer:
    """Driver for an ESC/P 9-pin dot matrix printer.

    Use as a context manager to ensure proper initialization and cleanup:

        with Printer(transport) as p:
            p.writeln("Hello, world!")

    On enter, sends a reset sequence and selects the configured code page.
    On exit, flushes and closes the transport.
    """

    def __init__(
        self,
        transport: Transport,
        code_page: str = "cp857",
    ) -> None:
        self._transport = transport
        self._code_page = code_page

    def __enter__(self) -> Printer:
        self._transport.write(codes.RESET)
        self._transport.write(code_page_command(self._code_page))
        return self

    def __exit__(self, *exc: object) -> None:
        self._transport.flush()
        self._transport.close()

    # ── Text output ──────────────────────────────────────────────────

    def write(self, text: str) -> None:
        """Write text, encoded with the configured code page."""
        self._transport.write(encode(text, self._code_page))

    def writeln(self, text: str) -> None:
        """Write text followed by a line feed."""
        self.write(text)
        self._transport.write(codes.LINE_FEED)

    # ── Raw output ───────────────────────────────────────────────────

    def raw(self, data: bytes) -> None:
        """Write raw bytes directly to the transport."""
        self._transport.write(data)

    # ── Style context managers ───────────────────────────────────────

    @contextmanager
    def bold(self) -> Generator[None, None, None]:
        """Context manager for bold text."""
        self._transport.write(codes.BOLD_ON)
        yield
        self._transport.write(codes.BOLD_OFF)

    @contextmanager
    def underline(self) -> Generator[None, None, None]:
        """Context manager for underlined text."""
        self._transport.write(codes.UNDERLINE_ON)
        yield
        self._transport.write(codes.UNDERLINE_OFF)

    @contextmanager
    def condensed(self) -> Generator[None, None, None]:
        """Context manager for condensed text."""
        self._transport.write(codes.CONDENSED_ON)
        yield
        self._transport.write(codes.CONDENSED_OFF)

    @contextmanager
    def double_width(self) -> Generator[None, None, None]:
        """Context manager for double-width text."""
        self._transport.write(codes.DOUBLE_WIDTH_ON)
        yield
        self._transport.write(codes.DOUBLE_WIDTH_OFF)

    @contextmanager
    def double_height(self) -> Generator[None, None, None]:
        """Context manager for double-height text."""
        self._transport.write(codes.DOUBLE_HEIGHT_ON)
        yield
        self._transport.write(codes.DOUBLE_HEIGHT_OFF)

    @contextmanager
    def double_strike(self) -> Generator[None, None, None]:
        """Context manager for double-strike (two-pass, darker output)."""
        self._transport.write(codes.DOUBLE_STRIKE_ON)
        yield
        self._transport.write(codes.DOUBLE_STRIKE_OFF)

    @contextmanager
    def char_style(self, style: int) -> Generator[None, None, None]:
        """Context manager for character style (0=normal, 1=outline, 2=shadow, 3=outline+shadow)."""
        self._transport.write(codes.char_style(style))
        yield
        self._transport.write(codes.char_style(0))

    # ── Pitch ────────────────────────────────────────────────────────

    def set_pitch(self, cpi: Literal[10, 12, 17]) -> None:
        """Set character pitch.

        Args:
            cpi: Characters per inch — 10, 12, or 17.
                 17 cpi is achieved by selecting 10 cpi + condensed mode.
        """
        if cpi == 10:
            self._transport.write(codes.PITCH_10)
            self._transport.write(codes.CONDENSED_OFF)
        elif cpi == 12:
            self._transport.write(codes.PITCH_12)
            self._transport.write(codes.CONDENSED_OFF)
        elif cpi == 17:
            self._transport.write(codes.PITCH_10)
            self._transport.write(codes.CONDENSED_ON)
        else:
            raise ValueError(f"Unsupported pitch: {cpi} cpi. Use 10, 12, or 17.")

    # ── Page control ─────────────────────────────────────────────────

    def line_feed(self) -> None:
        """Send a line feed."""
        self._transport.write(codes.LINE_FEED)

    def form_feed(self) -> None:
        """Send a form feed (advance to top of next page)."""
        self._transport.write(codes.FORM_FEED)

    def set_page_length_lines(self, n: int) -> None:
        """Set page length in lines (1-127)."""
        self._transport.write(codes.page_length_lines(n))

    def set_page_length_inches(self, n: int) -> None:
        """Set page length in inches (1-22)."""
        self._transport.write(codes.page_length_inches(n))

    # ── Line spacing ────────────────────────────────────────────────

    def set_line_spacing(self, n: int) -> None:
        """Set line spacing to n/216 inch."""
        self._transport.write(codes.line_spacing_216(n))

    def reset_line_spacing(self) -> None:
        """Reset to default 1/6 inch line spacing."""
        self._transport.write(codes.LINE_SPACING_RESET)

    # ── Bit-image graphics ──────────────────────────────────────────

    def bit_image(self, columns: bytes, *, mode: int = 1) -> None:
        """Print one horizontal strip of 8-pin bit-image graphics.

        Args:
            columns: One byte per column — 8 vertical pins per byte,
                     MSB = top pin.
            mode: 0 = single density (60 dpi), 1 = double density (120 dpi).
        """
        self._transport.write(codes.bit_image(mode, columns))
