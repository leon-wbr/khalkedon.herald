# Printing the Herald: Getting ESC/P Working on the OKI Microline 1120

The Khalkedon Herald is a daily newsletter composed in Python and rendered
as a raw ESC/P byte stream — meant to be printed on an OKI Microline 1120
dot matrix printer.  Getting the first clean print took some detective work.
Here's what we learned.


## The setup

The Herald pipeline works like this:

1. **Compose** — Python assembles the page: headlines, weather, dispatches,
   an xkcd comic, all laid out to a 96-column × 66-line grid.
2. **Render** — The `render_escp` module converts the composed text into a
   binary ESC/P byte stream, embedding escape sequences for bold, pitch
   changes, code page selection, and bit-image graphics.
3. **Print** — The `.bin` file is transferred to the machine with the printer
   and sent with `cat herald.bin > /dev/usb/lp0`.


## Problem 1: Escape sequences ignored

The printer was printing plain text but completely ignoring every ESC/P
command — no bold, no pitch changes, nothing.

### Cause

The OKI ML1120 supports three emulation modes, configurable through its
hardware menu:

| Mode | Command set |
|------|-------------|
| **EPSON** (EPS FX) | Epson FX — the ESC/P standard |
| **IBM III** | IBM Proprinter III |
| **ML** | OKI native Microline |

Our driver sends Epson FX commands (`ESC @`, `ESC E`, `ESC M`, `ESC *`,
etc.).  The printer was set to a different emulation mode, so it didn't
recognise them.

### Fix

Enter Menu Mode (hold SEL while powering on), navigate to
**Printer control menu > Emulation Mode**, and set it to **EPSON**.

We also set:

- **Symbol sets > Character Set** → Set II (enables the full upper-128
  code page characters)
- **Symbol sets > Code Page** → Turkey_857 (matches our cp857 default)

### Diagnosis trick

We created a minimal binary test file:

```bash
printf '\x1b@\x1bEBold test\x1bF Normal test\n' > test-escp.bin
cat test-escp.bin > /dev/usb/lp0
```

If "Bold test" prints bold and "Normal test" prints normal, ESC/P is
working.  If both print the same, the emulation mode is wrong.


## Problem 2: Degree signs and special characters corrupted

The weather line should read `18°C` but the degree sign was printing as
garbage.  Line-drawing characters were also broken.

### Cause: wrong code page command

The driver was using `ESC ( t` to select code pages, with cp857 (Turkish)
mapped to PC437 as a fallback — because the developer assumed cp857 wasn't
available through `ESC ( t`.

But the ML1120 manual (p. 102) documents `ESC R n` — the Foreign Character
Set Select command — which supports cp857 natively at **PN = 57**.

The correct initialisation sequence is:

```
ESC t 1      → activate Epson Graphics character table (upper 128 chars)
ESC R 57     → select Turkey 857 code page
```

In bytes: `1b 74 01 1b 52 39`.

### Cause: UTF-8 corruption in the binary file

A separate issue: the `.bin` file had been saved through a text/UTF-8 path
(likely a browser download or curl without `--output`).  Binary bytes like
`0xF8` (the cp857 degree sign) are invalid UTF-8, so they were silently
replaced with `U+FFFD` — which encodes as `ef bf bd` in UTF-8.  Three bytes
where one should be, and the wrong three bytes at that.

### Fix

Updated `encoding.py` to use the correct ESC R PN values from the manual:

```python
CODEC_TO_ESCP = {
    "cp437": 0,    # American ASCII
    "cp850": 26,   # Multilingual 850
    "cp857": 57,   # Turkey 857
    "cp860": 28,   # Portugal 860
    "cp863": 43,   # Canada French
    "cp865": 27,   # Norway 865
}
```

And updated `code_page_command()` to emit `ESC t 1` + `ESC R n` instead of
`ESC ( t`.


## Problem 3: Image prints a few lines, then ejects empty pages

The xkcd comic is rendered as 76 horizontal strips of 8-pin bit-image
graphics, each 960 columns wide at 120 dpi double density.  The first
strip or two would print, then the printer would spit out several blank
pages.

### Cause

The bit-image command `ESC *` encodes the column count in two bytes.
The question is *how*:

| Encoding | Formula | 960 columns | nL/n1 | nH/n2 |
|----------|---------|-------------|-------|-------|
| **Epson standard** | nL + nH × 256 | 192 + 3×256 = 960 | 192 (0xC0) | 3 |
| OKI native | n1 + n2 × 255 | 195 + 3×255 = 960 | 195 (0xC3) | 3 |

Our code was using the OKI native encoding (n2 × 255), but the printer in
**Epson FX emulation** expects the standard encoding (nH × 256).

When the printer received n1=195, n2=3, it calculated 195 + 3×256 = **963**
columns — and tried to read 963 bytes of image data instead of 960.  Those
3 extra bytes consumed the line feed and the start of the next ESC command.

After each strip, the command stream shifted by 3 bytes.  Within a few
strips, image data bytes were being interpreted as commands.  Any `0x0C`
byte in the image data triggered a form feed — hence the blank pages.

The first strip appeared to print correctly because the data itself was
fine; the desync only manifested on the *next* command.

### Fix

Changed `codes.py` from:

```python
n2 = n // 255
n1 = n % 255
```

to:

```python
nL = n & 0xFF
nH = (n >> 8) & 0xFF
```

### Why it only matters above 255 columns

For column counts under 256, both encodings produce identical bytes
(n2/nH = 0, so the multiplier doesn't matter).  The bug only manifests
with wider images — exactly the kind you'd use for a full-width comic
strip.


## Diagnostic test page

We created `examples/test_diagnostic.py` which generates a binary file
that exercises every feature:

- Full ASCII range (32–126)
- Degree sign and Turkish characters (ç, ğ, ı, ö, ş, ü)
- Box-drawing characters (both Unicode-encoded and raw cp857 bytes)
- Complete cp857 upper-half dump (128–255)
- Bitmap images: smiley face, striped bar, solid bar

This is useful for verifying the printer setup after any changes.


## Verifying a binary file

To check a `.bin` file for the issues described above:

```python
data = open("herald.bin", "rb").read()

# 1. Check for UTF-8 corruption
assert data.count(b'\xef\xbf\xbd') == 0, "File contains UTF-8 replacement chars"

# 2. Check header (ESC @ + ESC t 1 + ESC R 57)
assert data[:8] == b'\x1b\x40\x1b\x74\x01\x1b\x52\x39'

# 3. Check bit-image encoding (find first ESC *)
i = data.index(b'\x1b\x2a')
nL, nH = data[i+3], data[i+4]
cols = nL + nH * 256
assert cols == 960, f"Expected 960 columns, got {cols}"
```


## Lessons

1. **Check the emulation mode first.** An OKI ML1120 in IBM mode will
   silently ignore every Epson command.  A one-minute trip to the hardware
   menu saves hours of debugging.

2. **Read the actual manual.** The cp857 code page *is* supported — just
   through `ESC R 57`, not through the command we assumed.  The manual's
   Appendix A command summary (p. 163) is the fastest way to check
   compatibility.

3. **Binary means binary.** Never let ESC/P data pass through a text
   encoding layer.  `curl --output file.bin`, not `curl > file.bin` in a
   locale that assumes UTF-8.  Write files with `"wb"`, not `"w"`.

4. **Emulation affects encoding.** The OKI ML1120 manual documents its
   native n1 + n2×255 column encoding, but in Epson FX emulation mode
   it expects the Epson standard nL + nH×256.  When in Rome, speak Roman.
