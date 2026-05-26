"""Text encoding for dot matrix printers with code page selection."""

from __future__ import annotations

from microline.codes import CODE_PAGE_SELECT, foreign_char_set

# Maps Python codec names to OKI ML1120 ESC R n values (PN >= 21
# select full code pages).
# Reference: OKI ML1120 Technical Reference Guide, p.102.
CODEC_TO_ESCP: dict[str, int] = {
    "cp437": 0,    # American (ODA/INT) ASCII (OEL)
    "cp850": 26,   # Multilingual 850
    "cp857": 57,   # Turkey 857
    "cp860": 28,   # Portugal 860
    "cp863": 43,   # Canada French
    "cp865": 27,   # Norway 865
}


# Unicode characters that have no cp857 equivalent, mapped to ASCII
# approximations suitable for dot-matrix output.
_FALLBACK: dict[int, str] = {
    0x2013: "-",   # EN DASH → hyphen
    0x2014: "--",  # EM DASH → double hyphen
    0x2018: "'",   # LEFT SINGLE QUOTATION MARK
    0x2019: "'",   # RIGHT SINGLE QUOTATION MARK
    0x201C: '"',   # LEFT DOUBLE QUOTATION MARK
    0x201D: '"',   # RIGHT DOUBLE QUOTATION MARK
    0x2026: "...", # HORIZONTAL ELLIPSIS
    0x00A0: " ",   # NO-BREAK SPACE
}


def encode(text: str, code_page: str = "cp857") -> bytes:
    """Encode a string using the specified code page.

    Characters that are not representable in the code page but have a
    known ASCII approximation (curly quotes, dashes, etc.) are replaced
    automatically.

    Args:
        text: The string to encode.
        code_page: Python codec name (default: cp857 for Turkish).

    Returns:
        The encoded bytes.

    Raises:
        UnicodeEncodeError: If the text contains characters not
            representable in the selected code page and no fallback
            is defined.
    """
    text = text.translate(_FALLBACK)
    return text.encode(code_page)


def code_page_command(code_page: str) -> bytes:
    """Return the ESC/P byte sequence to select a code page on the printer.

    Sends ESC t 1 (activate Epson Graphics character table) followed by
    ESC R n (select foreign character set / code page).
    Reference: OKI ML1120 Technical Reference Guide, pp.102, 105.

    Args:
        code_page: Python codec name (e.g. "cp857").

    Returns:
        The full byte sequence to send to the printer.

    Raises:
        ValueError: If the code page is not in the supported mapping.
    """
    if code_page not in CODEC_TO_ESCP:
        raise ValueError(
            f"Code page {code_page!r} is not supported. "
            f"Supported: {', '.join(sorted(CODEC_TO_ESCP))}"
        )
    pn = CODEC_TO_ESCP[code_page]
    return CODE_PAGE_SELECT + foreign_char_set(pn)
