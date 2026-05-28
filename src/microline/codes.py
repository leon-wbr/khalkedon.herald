"""ESC/P control-code byte constants for 9-pin Epson FX / OKI ML1120.

Every constant includes a comment with the human-readable ESC/P code
for cross-referencing against the OKI ML1120 / Epson FX command reference.
"""

# ── Printer control ──────────────────────────────────────────────────

RESET = b"\x1b\x40"  # ESC @  — Initialize printer

# ── Text style ───────────────────────────────────────────────────────

BOLD_ON = b"\x1b\x45"   # ESC E  — Bold on
BOLD_OFF = b"\x1b\x46"  # ESC F  — Bold off

UNDERLINE_ON = b"\x1b\x2d\x01"   # ESC - 1  — Underline on
UNDERLINE_OFF = b"\x1b\x2d\x00"  # ESC - 0  — Underline off

CONDENSED_ON = b"\x0f"   # SI   (0x0F) — Condensed on
CONDENSED_OFF = b"\x12"  # DC2  (0x12) — Condensed off

DOUBLE_WIDTH_ON = b"\x1b\x57\x01"   # ESC W 1  — Double-width on
DOUBLE_WIDTH_OFF = b"\x1b\x57\x00"  # ESC W 0  — Double-width off

DOUBLE_HEIGHT_ON = b"\x1b\x77\x01"   # ESC w 1  — Double-height on
DOUBLE_HEIGHT_OFF = b"\x1b\x77\x00"  # ESC w 0  — Double-height off

DOUBLE_STRIKE_ON = b"\x1b\x47"   # ESC G  — Double-strike on (two-pass, darker)
DOUBLE_STRIKE_OFF = b"\x1b\x48"  # ESC H  — Double-strike off

EMPHASIZED_ON = b"\x1b\x45"   # ESC E  — Emphasized on (horiz shifted double-dot)
EMPHASIZED_OFF = b"\x1b\x46"  # ESC F  — Emphasized off


def char_style(n: int) -> bytes:
    """ESC q n — Select character style.

    n=0: Normal, n=1: Outline, n=2: Shadow, n=3: Outline+Shadow.
    Characters are algorithmically produced. Does not work with line graphics.
    ML1120: EPS FX / IBM III compatible.
    """
    return b"\x1b\x71" + bytes([n])


# ── Pitch ────────────────────────────────────────────────────────────

PITCH_10 = b"\x1b\x50"  # ESC P  — Select 10 cpi
PITCH_12 = b"\x1b\x4d"  # ESC M  — Select 12 cpi
# 17 cpi = 10 cpi + condensed: send PITCH_10 then CONDENSED_ON

# ── Line / page control ─────────────────────────────────────────────

LINE_FEED = b"\x0a"  # LF (0x0A) — Line feed
FORM_FEED = b"\x0c"  # FF (0x0C) — Form feed

# ── Code page ────────────────────────────────────────────────────────

CODE_PAGE_SELECT = b"\x1b\x74\x01"  # ESC t 1  — Select Epson Graphics character table


def foreign_char_set(n: int) -> bytes:
    """ESC R n — Select foreign character set / code page.

    On the OKI ML1120 (EPS FX mode), values 0–20 select international
    character substitutions; values >= 21 select full code pages.
    Reference: ML1120 Technical Reference Guide, p.102.
    """
    return b"\x1b\x52" + bytes([n])


# ── Helper functions (commands with variable parameters) ─────────────


def page_length_lines(n: int) -> bytes:
    """ESC C n — Set page length in lines (1-127)."""
    return b"\x1b\x43" + bytes([n])


def page_length_inches(n: int) -> bytes:
    """ESC C 0 n — Set page length in inches (1-22)."""
    return b"\x1b\x43\x00" + bytes([n])


# ── Line spacing ────────────────────────────────────────────────────

LINE_SPACING_RESET = b"\x1b\x32"  # ESC 2  — Reset to default 1/6" line spacing


def line_spacing_216(n: int) -> bytes:
    """ESC 3 n — Set line spacing to n/216 inch (0-255)."""
    return b"\x1b\x33" + bytes([n & 0xFF])


# ── Bit-image graphics ─────────────────────────────────────────────


def bit_image(mode: int, columns: bytes) -> bytes:
    """ESC * m nL nH d1..dn — 9-pin bit-image command.

    In Epson FX emulation mode, the column count is encoded as
    nL + nH * 256 (standard Epson encoding).

    Args:
        mode: 0 = single density (60 dpi), 1 = double density (120 dpi).
        columns: One byte per column. Each byte encodes 8 vertical pins
                 (MSB = top pin).

    Returns:
        The complete ESC * command including header and column data.
    """
    n = len(columns)
    nL = n & 0xFF
    nH = (n >> 8) & 0xFF
    return b"\x1b\x2a" + bytes([mode, nL, nH]) + columns


