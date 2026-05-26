"""Compose the daily Herald page using the typesetter and connectors."""

from __future__ import annotations

import asyncio
import datetime
import logging
import textwrap
from dataclasses import dataclass
from typing import Any, Callable

log = logging.getLogger(__name__)

from connectors import ConnectorResult, ConnectorError, ConnectorSpec, ErrorPolicy, run_connectors
from connectors.sources.weather import WeatherConnector
from connectors.sources.onthisday import OnThisDayConnector
from connectors.sources.currency import CurrencyConnector
from connectors.sources.earthquakes import EarthquakesConnector
from connectors.sources.cartoon import CartoonConnector
from connectors.sources.sunmoon import SunMoonConnector
from typesetter import Page, pad, rule, wrap, blank, bar, box, columns, justify3, banner

PAGE_WIDTH = 96
PAGE_HEIGHT = 66

# xkcd layout: portrait comics use a narrower centered box
XKCD_PORTRAIT_THRESHOLD = 0.7  # narrower than this → half-width centered box
XKCD_PORTRAIT_W = 48           # half-page width for portrait comics
XKCD_MIN_H = 8                 # minimum box height for readability
XKCD_MAX_H = 25                # max box height (~40% of page)


@dataclass
class Section:
    """A page section with its rendered lines, priority, and optional stretch."""

    name: str
    lines: list[str]
    priority: int
    stretch: Callable[[int], list[str]] | None = None


FILLER_POOL: list[str] = [
    (
        "CLASSIFIED -- Skilled oarsman seeks daily passage across the Bosphorus. "
        "Will row in any weather. References available from the harbourmaster. "
        "Apply at the Herald office before noon."
    ),
    (
        "The editors remind readers that the Byzantion Bugle remains, as ever, "
        "unfit for wrapping fish. Its correspondent was last seen on our shore, "
        "notebook in hand, copying our headlines. We are flattered."
    ),
    (
        "NOTICE -- The Khalkedon Philosophical Society meets each Tuesday at "
        "the old lighthouse. This week's question: if a city is called blind, "
        "does it see itself more clearly? All are welcome. Lanterns provided."
    ),
    (
        "LOST & FOUND -- One brass telescope, salt-spotted, found near the "
        "ferry landing. Owner may claim it at the Herald office. Must describe "
        "the inscription. We have read it and are moved."
    ),
    (
        "ADVERTISEMENT -- Madame Terzi's Tea House, est. 1923. The finest view "
        "of the city across the water. Come for the tea, stay for the arguments. "
        "Reservations unnecessary; opinions mandatory."
    ),
    (
        "A THOUGHT FOR THE DAY -- The oracle said the founders of Khalkedon "
        "were blind. Perhaps. But they chose the shore where the sun rises. "
        "The other side only sees it set."
    ),
]


def filler_block(width: int, height: int) -> list[str]:
    """Return a decorative filler block of exactly *height* lines at *width*.

    Picks a text from the pool, wraps it in a box, and pads to fit.
    """
    from typesetter import box, wrap, blank, pad

    inner_w = width - 4  # box border + padding

    # Find the pool entry whose box height is closest to target
    best_text = FILLER_POOL[0]
    best_diff = 999
    for text in FILLER_POOL:
        wrapped = wrap(text, inner_w)
        # box adds 2 lines (top + bottom border)
        box_h = len(wrapped) + 2
        diff = abs(box_h - height)
        if diff < best_diff:
            best_diff = diff
            best_text = text

    content = wrap(best_text, inner_w)
    boxed = box(content, width, title="~")

    # Pad or trim to exact height
    if len(boxed) < height:
        # Insert blank lines inside the box before the bottom border
        padding_needed = height - len(boxed)
        inner_blanks = [f"│ {blank(inner_w)} │" for _ in range(padding_needed)]
        boxed = boxed[:-1] + inner_blanks + boxed[-1:]
    elif len(boxed) > height:
        # Trim content lines from the box (keep top border, trim body, keep bottom)
        body_budget = height - 2  # top + bottom border
        boxed = [boxed[0]] + boxed[1 : 1 + body_budget] + [boxed[-1]]

    return boxed[:height]


def _letterspace(text: str) -> str:
    """Add spaces between characters: 'ABC' -> 'A B C'."""
    return "   ".join(text)


def _section_rule(title: str, width: int) -> str:
    """Format: --[ TITLE ]---...--- to fill width."""
    inner = f"--[ {title} ]"
    return inner + "-" * (width - len(inner))


def _add(page: Page, lines: list[str]) -> None:
    for line in lines:
        page.add(line)


def _xkcd_box(width: int, height: int, cartoon: dict | None) -> list[str]:
    """Build a placeholder box for the xkcd comic at a given char size.

    *width* and *height* are in characters. The box includes a border.
    """
    inner_w = width - 2

    def _line(text: str = "") -> str:
        return "|" + pad(text, inner_w, "center") + "|"

    top = "+" + "-" * inner_w + "+"
    bottom = top

    title_str = ""
    if cartoon:
        num = f"xkcd #{cartoon.get('num', '')}" if cartoon.get("num") else "xkcd"
        title_str = cartoon.get("title", "")

    body_lines = [_line()]
    if cartoon:
        body_lines.append(_line(title_str))
        body_lines.append(_line())
        # Fill middle with placeholder
        fill_lines = max(0, height - 6)
        for _ in range(fill_lines):
            body_lines.append(_line())
        body_lines.append(_line("(bit-image on paper)"))
    else:
        fill_lines = max(0, height - 4)
        for _ in range(fill_lines):
            body_lines.append(_line())
        body_lines.append(_line("(no comic today)"))
    body_lines.append(_line())

    return [top] + body_lines + [bottom]


def _estimate_xkcd_char_height(cartoon: dict, target_width_chars: int) -> int:
    """Estimate how many text lines the comic will occupy when scaled.

    The OKI ML-1120 at 12 cpi prints ~10 pixels per character width.
    At 9-pin mode, each pass is 8 pixels tall + 1 dot gap.
    So aspect ratio in characters ≈ pixel ratio × 0.6 (chars are taller
    than wide on a dot matrix).
    """
    aspect = cartoon.get("aspect_ratio", 1.0)
    if aspect <= 0:
        aspect = 1.0
    # Each char cell is roughly 1.7× taller than wide on a dot matrix
    char_height = int(target_width_chars / aspect * 0.5)
    return max(XKCD_MIN_H, min(char_height, XKCD_MAX_H))


# -- Section builders --


def _build_masthead(date: datetime.date, edition_no: int, weather: dict | None) -> list[str]:
    weather_line = "Morning Edition"
    if weather:
        desc = weather["description"]
        temp = weather["temp_c"]
        weather_line = f"{desc}, {temp:.0f}\u00b0"

    short_date = date.strftime("%a %d %b %Y")

    return [
        rule(PAGE_WIDTH, char="="),
        pad(_letterspace("THE KHALKEDON HERALD"), PAGE_WIDTH, "center"),
        pad("---  A  clear  view  from  the  City  of  the  Blind  ---", PAGE_WIDTH, "center"),
        rule(PAGE_WIDTH, char="-"),
        justify3(f"  No. {edition_no}", weather_line, f"{short_date}  ", PAGE_WIDTH),
        rule(PAGE_WIDTH, char="="),
    ]


def _build_dispatches(dispatches: list = ()) -> list[str]:
    """Dispatches section — renders 3 reader submissions into columns."""
    col_w1 = 32
    col_w2 = 30
    col_w3 = 30
    gutter = 2
    widths = [col_w1, col_w2, col_w3]

    col_lines: list[list[str]] = []
    for i, submission in enumerate(dispatches):
        w = widths[i]
        col = wrap(submission.body, w)
        if submission.pen_name:
            col.append(blank(w))
            col.extend(wrap(f"   -- {submission.pen_name}", w))
        col_lines.append(col)

    lines = [
        blank(PAGE_WIDTH),
        pad(_section_rule("DISPATCHES", PAGE_WIDTH), PAGE_WIDTH),
        blank(PAGE_WIDTH),
        pad("  Letters and offerings from readers, drawn from the pool.", PAGE_WIDTH),
        blank(PAGE_WIDTH),
    ]
    lines.extend(columns(col_lines, widths=widths, gutter=gutter))
    lines.append(blank(PAGE_WIDTH))
    lines.append(rule(PAGE_WIDTH, char="-"))
    return lines


def _build_feature_article(feature_submission=None) -> list[str]:
    """Feature article — from a reader submission, LLM-generated, or placeholder."""

    if feature_submission is not None:
        article_text = feature_submission.body
        title = "FROM OUR READERS"
        byline = (
            f"by {feature_submission.pen_name}"
            if feature_submission.pen_name
            else "from the Herald's feature desk"
        )
    else:
        from herald.llm import generate, load_prompt

        generated = None
        try:
            system = load_prompt("article")
            generated = generate(system, "Write today's feature article.")
        except Exception:
            log.debug("Feature article LLM generation failed, using fallback", exc_info=True)

        if generated:
            article_text = generated
            try:
                title_gen = generate(
                    "You are a newspaper headline writer. Given an article, respond with a short headline (2-4 words, max 25 characters). ALL CAPS. Nothing else.",
                    generated,
                )
            except Exception:
                title_gen = None
            title = title_gen.strip() if title_gen else "TODAY'S FEATURE"
        else:
            article_text = (
                "For most of its long life this shore answered to Khalkedon "
                "-- Greek Chalcedon, the town an oracle is said to have "
                "dismissed as the City of the Blind. It held that name "
                "through antiquity and through the long Byzantine centuries, "
                "while the great city across the water rose, fell, and "
                "renamed itself more than once.\n\n"
                "And so it became Kad\u0131k\u00f6y, the Village of the Judge. "
                "A place, like a newspaper, can answer to more than one name. "
                "It is only ever a question of who is doing the calling."
            )
            title = "THE VILLAGE OF THE JUDGE"
        byline = "from the Herald's feature desk"

    spaced = _letterspace(title)
    display_title = spaced if len(spaced) <= PAGE_WIDTH else title

    header = [
        blank(PAGE_WIDTH),
        pad(display_title, PAGE_WIDTH, "center"),
        pad(byline, PAGE_WIDTH, "center"),
        blank(PAGE_WIDTH),
    ]

    lines = header
    for paragraph in article_text.split("\n\n"):
        paragraph = paragraph.strip()
        if paragraph:
            lines.extend(wrap(paragraph, PAGE_WIDTH))
            lines.append(blank(PAGE_WIDTH))

    lines.append(rule(PAGE_WIDTH, char="-"))
    return lines


def _build_state_and_weather(
    currency: dict | None,
    weather: dict | None,
    sunmoon: dict | None,
    *,
    max_lines: int | None = None,
) -> list[str]:
    """State of the City and weather detail, side by side in boxes."""
    left_w = 48
    right_w = 44
    gutter = 4

    # -- Left box: State of the City --
    left_inner = left_w - 4
    left_content: list[str] = []

    if currency:
        rates = currency["rates"]
        left_content.append(pad("The lira at today's fixing --", left_inner))
        left_content.append(blank(left_inner))

        usd = rates.get("USD", 0)
        eur = rates.get("EUR", 0)
        gbp = rates.get("GBP", 0)
        chf = rates.get("CHF", 0)

        left_content.append(pad(
            f"  Dollar  {usd:>8.2f}      Euro  {eur:>8.2f}",
            left_inner,
        ))
        left_content.append(pad(
            f"  Pound   {gbp:>8.2f}      Franc {chf:>8.2f}",
            left_inner,
        ))
    else:
        left_content.append(pad("Rates unavailable today.", left_inner))

    left_box = box(left_content, left_w, title="STATE OF THE CITY")

    # -- Right box: Weather + Sun/Moon --
    right_inner = right_w - 4
    right_content: list[str] = []

    if weather:
        right_content.append(pad(
            f"{weather['description']}, {weather['temp_c']:.0f}\u00b0"
            f" (feels {weather['feels_like_c']:.0f}\u00b0)",
            right_inner,
        ))
        right_content.append(pad(
            f"Wind {weather['wind_kmh']:.0f} km/h, "
            f"humidity {weather['humidity_pct']}%",
            right_inner,
        ))
    else:
        right_content.append(pad("Weather unavailable.", right_inner))

    if sunmoon:
        right_content.append(blank(right_inner))
        right_content.append(pad(
            f"Sunrise {sunmoon['sunrise']}   "
            f"Sunset {sunmoon['sunset']}",
            right_inner,
        ))
        phase = sunmoon.get("moon_phase", 0)
        if phase < 1.85:
            moon = "New Moon"
        elif phase < 5.53:
            moon = "Waxing Crescent"
        elif phase < 9.22:
            moon = "First Quarter"
        elif phase < 12.91:
            moon = "Waxing Gibbous"
        elif phase < 16.61:
            moon = "Full Moon"
        elif phase < 20.30:
            moon = "Waning Gibbous"
        elif phase < 23.99:
            moon = "Last Quarter"
        else:
            moon = "Waning Crescent"
        right_content.append(pad(f"Moon: {moon}", right_inner))

    right_box = box(right_content, right_w, title="WEATHER & SKY")

    # Equalize box heights so borders align side-by-side
    if len(left_box) < len(right_box):
        diff = len(right_box) - len(left_box)
        left_blanks = [f"│ {blank(left_inner)} │" for _ in range(diff)]
        left_box = left_box[:-1] + left_blanks + left_box[-1:]
    elif len(right_box) < len(left_box):
        diff = len(left_box) - len(right_box)
        right_blanks = [f"│ {blank(right_inner)} │" for _ in range(diff)]
        right_box = right_box[:-1] + right_blanks + right_box[-1:]

    # With max_lines: add blank padding inside both boxes so they fill target height.
    # The section has 1 leading blank + the columns rows.
    if max_lines is not None:
        current_col_h = max(len(left_box), len(right_box))
        current_total = 1 + current_col_h  # 1 leading blank
        padding_needed = max_lines - current_total
        if padding_needed > 0:
            # Insert equal blank lines before the bottom border of each box
            left_blanks = [f"│ {blank(left_inner)} │" for _ in range(padding_needed)]
            right_blanks = [f"│ {blank(right_inner)} │" for _ in range(padding_needed)]
            left_box = left_box[:-1] + left_blanks + left_box[-1:]
            right_box = right_box[:-1] + right_blanks + right_box[-1:]

    lines = [blank(PAGE_WIDTH)]
    lines.extend(columns([left_box, right_box], widths=[left_w, right_w], gutter=gutter))
    return lines


def _xkcd_comic_lines(cartoon: dict) -> list[str]:
    """Build the comic box for any aspect ratio, always full page width.

    Landscape/square comics render at full width.
    Portrait comics render at XKCD_PORTRAIT_W, centered on the page.
    """
    aspect = cartoon.get("aspect_ratio", 1.0)
    is_portrait = aspect < XKCD_PORTRAIT_THRESHOLD

    if is_portrait:
        box_w = XKCD_PORTRAIT_W
        box_h = _estimate_xkcd_char_height(cartoon, box_w)
        box_lines = _xkcd_box(box_w, box_h, cartoon)
        # Center each line on the page
        return [pad(line, PAGE_WIDTH, "center") for line in box_lines]
    else:
        box_h = _estimate_xkcd_char_height(cartoon, PAGE_WIDTH)
        return _xkcd_box(PAGE_WIDTH, box_h, cartoon)


def _build_on_this_day_with_cartoon(
    date: datetime.date,
    otd_data: dict | None,
    cartoon: dict | None,
    *,
    max_lines: int | None = None,
) -> list[str]:
    """On This Day events, with xkcd comic below.

    The comic is always placed below the events at readable size.
    """
    title = f"ON THIS DAY -- {date.day} {date.strftime('%b').upper()}"

    # Build comic lines (if any) to know their cost
    comic_lines: list[str] = []
    if cartoon:
        comic_lines.append(blank(PAGE_WIDTH))
        comic_lines.extend(_xkcd_comic_lines(cartoon))

    # Overhead: header (blank + rule + blank = 3) + trailing (blank + rule = 2) + comic
    overhead = 3 + 2 + len(comic_lines)

    all_events = (otd_data or {}).get("events") or []

    header: list[str] = [
        blank(PAGE_WIDTH),
        pad(_section_rule(title, PAGE_WIDTH), PAGE_WIDTH),
        blank(PAGE_WIDTH),
    ]

    year_col = 4  # width for year (right-aligned)
    gap = 3       # spaces between year and text
    indent = " " * (year_col + gap)

    def _wrap_event(event: dict) -> list[str]:
        year_str = str(event["year"]).rjust(year_col)
        first_prefix = f"{year_str}{' ' * gap}"
        raw = textwrap.wrap(
            event["text"],
            width=PAGE_WIDTH,
            initial_indent=first_prefix,
            subsequent_indent=indent,
            break_long_words=True,
            break_on_hyphens=False,
        )
        return [pad(line, PAGE_WIDTH) for line in raw]

    if max_lines is None:
        # Default: show up to 7 events
        events_to_show = all_events[:7]
        event_lines: list[str] = []
        if events_to_show:
            for event in events_to_show:
                event_lines.extend(_wrap_event(event))
        else:
            event_lines.extend(wrap("No notable events on record.", PAGE_WIDTH))
    else:
        # With max_lines: add events until we would exceed the budget
        event_budget = max_lines - overhead
        event_lines = []
        if all_events:
            for event in all_events:
                candidate = _wrap_event(event)
                if len(event_lines) + len(candidate) > event_budget:
                    break
                event_lines.extend(candidate)
        else:
            event_lines.extend(wrap("No notable events on record.", PAGE_WIDTH))

    lines = list(header)
    lines.extend(event_lines)
    lines.extend(comic_lines)
    lines.append(blank(PAGE_WIDTH))
    lines.append(rule(PAGE_WIDTH, char="-"))
    return lines


def _build_earthquakes(data: dict, max_lines: int | None = None) -> list[str]:
    quakes = data.get("quakes", [])
    if not quakes:
        return []
    # banner = 5 lines, trailing rule = 1 line
    header_lines = 5
    trailing_lines = 1
    overhead = header_lines + trailing_lines

    if max_lines is None:
        quakes_to_show = quakes[:5]
    else:
        # Add quakes until we would exceed max_lines
        quakes_to_show = []
        used = overhead
        for q in quakes:
            entry_lines = wrap(f"  M{q['mag']:.1f} -- {q['place']} at {q['time']}", PAGE_WIDTH)
            if used + len(entry_lines) > max_lines:
                break
            quakes_to_show.append(q)
            used += len(entry_lines)

    lines = list(banner("\u26a0 SEISMIC ACTIVITY IN THE MARMARA \u26a0", PAGE_WIDTH))
    for q in quakes_to_show:
        lines.extend(wrap(f"  M{q['mag']:.1f} -- {q['place']} at {q['time']}", PAGE_WIDTH))
    lines.append(rule(PAGE_WIDTH, char="-"))
    return lines


def _build_editorial(*, max_lines: int | None = None) -> list[str]:
    from herald.llm import generate, load_prompt

    fallback = (
        "It has reached me that the BYZANTION BUGLE, that smug rag from across the water, "
        "calls this paper \"provincial.\" I answer with dignity: we are provincial -- we are "
        "a province. Their city was founded by people who looked at our shore, our light, our "
        "morning, and chose the other side. History has never let them forget who was overlooked. "
        "We were called the City of the Blind. Fine. The blind, at least, listen."
        "        -- Levent \u00c7ulhao\u011flu, Editor"
    )

    generated = None
    try:
        system = load_prompt("editorial")
        generated = generate(system, "Write today's editor's note.")
    except Exception:
        log.debug("Editorial LLM generation failed, using fallback", exc_info=True)

    text = generated if generated else fallback

    inner = PAGE_WIDTH - 4
    content = wrap(text, inner)
    boxed = box(content, PAGE_WIDTH, title="FROM THE EDITOR'S DESK")

    # With max_lines: if there's room, add blank lines inside the box.
    # The section has 1 leading blank + the box lines.
    if max_lines is not None:
        current_total = 1 + len(boxed)
        padding_needed = max_lines - current_total
        if padding_needed > 0:
            inner_blanks = [f"│ {blank(inner)} │" for _ in range(padding_needed)]
            boxed = boxed[:-1] + inner_blanks + boxed[-1:]

    lines = [blank(PAGE_WIDTH)]
    lines.extend(boxed)
    return lines


def _build_tear_line() -> list[str]:
    return [
        blank(PAGE_WIDTH),
        rule(PAGE_WIDTH, char="="),
        pad(
            "-  -  -  -  -  -  -  -    T E A R   H E R E    -  -  -  -  -  -  -  -",
            PAGE_WIDTH,
            "center",
        ),
    ]


def _fetch_all(date: datetime.date) -> dict[str, Any]:
    """Run all connectors and return a dict of name -> data (or None if failed)."""
    specs = [
        ConnectorSpec(
            name="weather",
            connector=WeatherConnector({}),
            error_policy=ErrorPolicy.PLACEHOLDER,
        ),
        ConnectorSpec(
            name="onthisday",
            connector=OnThisDayConnector({}),
            error_policy=ErrorPolicy.PLACEHOLDER,
            params={"month": date.month, "day": date.day},
        ),
        ConnectorSpec(
            name="currency",
            connector=CurrencyConnector({}),
            error_policy=ErrorPolicy.PLACEHOLDER,
        ),
        ConnectorSpec(
            name="earthquakes",
            connector=EarthquakesConnector({}),
            error_policy=ErrorPolicy.SKIP,
        ),
        ConnectorSpec(
            name="cartoon",
            connector=CartoonConnector({}),
            error_policy=ErrorPolicy.SKIP,
        ),
        ConnectorSpec(
            name="sunmoon",
            connector=SunMoonConnector({}),
            error_policy=ErrorPolicy.PLACEHOLDER,
            params={"date": date},
        ),
    ]

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                results = pool.submit(asyncio.run, run_connectors(specs)).result()
        else:
            results = loop.run_until_complete(run_connectors(specs))
    except RuntimeError:
        results = asyncio.run(run_connectors(specs))

    data: dict[str, Any] = {}
    for result in results:
        if isinstance(result, ConnectorResult):
            data[result.connector_name] = result.data
        else:
            data[result.connector_name] = None
    return data


def compose_page(date: datetime.date, edition_no: int, *, issue_id: int | None = None) -> str:
    """Assemble a full Herald page for the given date.

    Returns a string of exactly PAGE_HEIGHT lines, each exactly PAGE_WIDTH chars.

    Uses a two-pass layout:
    1. Build all sections at default size.
    2. Place by priority, stretch to fill, insert filler for any gap.
    """
    data = _fetch_all(date)

    # -- Draw reader submissions if we have an issue_id --
    drawn_dispatches: list = []
    feature_submission = None
    if issue_id is not None:
        try:
            from herald.draw import draw_submissions
            drawn_dispatches, feature_submission = draw_submissions(issue_id)
        except Exception:
            pass

    # -- Fixed elements (always present) --
    masthead = _build_masthead(date, edition_no, data.get("weather"))
    tear = _build_tear_line()
    budget = PAGE_HEIGHT - len(masthead) - len(tear)

    # -- Pass 1: Build all sections at default size --
    sections: list[Section] = []

    # Earthquakes (priority 1)
    if data.get("earthquakes") and data["earthquakes"].get("quakes"):
        eq_lines = _build_earthquakes(data["earthquakes"])
        sections.append(Section(
            name="earthquakes",
            lines=eq_lines,
            priority=1,
            stretch=lambda target, d=data["earthquakes"]: _build_earthquakes(d, max_lines=target),
        ))

    # Dispatches (priority 2)
    if drawn_dispatches:
        sections.append(Section(
            name="dispatches",
            lines=_build_dispatches(drawn_dispatches),
            priority=2,
            stretch=None,
        ))

    # Feature article (priority 3)
    sections.append(Section(
        name="feature",
        lines=_build_feature_article(feature_submission),
        priority=3,
        stretch=None,
    ))

    # State/Weather (priority 4)
    state_lines = _build_state_and_weather(
        data.get("currency"), data.get("weather"), data.get("sunmoon"),
    )
    sections.append(Section(
        name="state_weather",
        lines=state_lines,
        priority=4,
        stretch=lambda target, c=data.get("currency"), w=data.get("weather"), s=data.get("sunmoon"): _build_state_and_weather(c, w, s, max_lines=target),
    ))

    # On This Day + cartoon (priority 5)
    otd_lines = _build_on_this_day_with_cartoon(
        date, data.get("onthisday"), data.get("cartoon"),
    )
    sections.append(Section(
        name="on_this_day",
        lines=otd_lines,
        priority=5,
        stretch=lambda target, dt=date, o=data.get("onthisday"), c=data.get("cartoon"): _build_on_this_day_with_cartoon(dt, o, c, max_lines=target),
    ))

    # Editorial (priority 6)
    editorial_lines = _build_editorial()
    sections.append(Section(
        name="editorial",
        lines=editorial_lines,
        priority=6,
        stretch=lambda target: _build_editorial(max_lines=target),
    ))

    # -- Pass 2: Place by priority, then stretch to fill --
    sections.sort(key=lambda s: s.priority)

    log.info(
        "Layout budget: %d lines (masthead=%d, tear=%d)",
        budget, len(masthead), len(tear),
    )
    for s in sections:
        log.info("  Built %-15s  %2d lines  priority=%d", s.name, len(s.lines), s.priority)

    placed: list[Section] = []
    used = 0
    for section in sections:
        remaining = budget - used
        if len(section.lines) <= remaining:
            placed.append(section)
            used += len(section.lines)
            log.info("  Placed %-15s  (%d/%d used)", section.name, used, budget)
        elif section.stretch is not None and remaining >= 6:
            # Try to rebuild the section at a smaller size
            shrunk = section.stretch(remaining)
            if len(shrunk) <= remaining:
                section.lines = shrunk
                placed.append(section)
                used += len(section.lines)
                log.info("  Shrunk %-15s  to %d lines (%d/%d used)", section.name, len(shrunk), used, budget)
            else:
                log.warning(
                    "  SKIPPED %-15s  needs %d lines even after shrink, only %d remain",
                    section.name, len(shrunk), remaining,
                )
        else:
            log.warning(
                "  SKIPPED %-15s  needs %d lines, only %d remain",
                section.name, len(section.lines), remaining,
            )

    # Stretch to fill
    slack = budget - used
    log.info("Slack before stretch: %d lines", slack)
    for section in placed:
        if section.stretch is not None and slack > 0:
            new_lines = section.stretch(len(section.lines) + slack)
            gained = len(new_lines) - len(section.lines)
            if gained > 0:
                section.lines = new_lines
                slack -= gained
                log.info("  Stretched %-15s  +%d lines (slack now %d)", section.name, gained, slack)

    # Filler for residual gap
    if slack >= 3:
        filler = filler_block(PAGE_WIDTH, slack)
        placed.append(Section(name="filler", lines=filler, priority=99))
        log.info("  Inserted filler: %d lines (slack was %d)", len(filler), slack)
        slack -= len(filler)

    if slack > 0:
        log.info("Residual slack: %d lines (absorbed by page padding)", slack)

    # -- Assemble page --
    page = Page(width=PAGE_WIDTH, height=PAGE_HEIGHT)

    _add(page, masthead)
    for section in placed:
        _add(page, section.lines)
    _add(page, tear)

    return page.render()
