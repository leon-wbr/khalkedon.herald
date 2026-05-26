import datetime
from unittest.mock import patch

from herald.compose import compose_page

MOCK_DATA = {
    "weather": {
        "temp_c": 22.5,
        "feels_like_c": 21.0,
        "description": "Partly cloudy",
        "wind_kmh": 12.0,
        "humidity_pct": 55,
        "sunrise": "05:32",
        "sunset": "20:18",
    },
    "onthisday": {
        "events": [
            {"year": 330, "text": "Constantinople is founded."},
            {"year": 1844, "text": "Samuel Morse sends the first telegraph message."},
            {"year": 1941, "text": "The German battleship Bismarck sinks HMS Hood."},
        ],
    },
    "currency": {
        "rates": {
            "USD": 38.5532,
            "EUR": 42.1234,
            "GBP": 49.8765,
            "CHF": 44.3210,
        },
        "date": "24.05.2026",
    },
    "earthquakes": None,
    "cartoon": {
        "title": "Test Comic",
        "alt": "A witty alt text",
        "img_url": "https://imgs.xkcd.com/comics/test.png",
        "img_bytes": b"",
        "img_width": 740,
        "img_height": 320,
        "aspect_ratio": 740 / 320,
    },
    "sunmoon": {
        "sunrise": "05:32",
        "sunset": "20:18",
        "solar_noon": "12:55",
        "moon_phase": 14.5,
    },
}


def _mock_fetch_all(date):
    return MOCK_DATA


class TestComposePage:
    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_returns_string(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert isinstance(result, str)

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_page_is_exactly_66_lines(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        assert len(lines) == 66

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_no_line_exceeds_96_chars(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        for i, line in enumerate(result.split("\n")):
            assert len(line) == 96, f"Line {i} is {len(line)} chars: {line!r:.60}"

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_masthead(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "K   H   A   L   K   E   D   O   N" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_edition_number(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "No. 47" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_tear_line(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "T E A R" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_weather(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "Partly cloudy" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_currency_rates(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "Dollar" in result
        assert "Euro" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_on_this_day(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "Constantinople" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_feature_article(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "VILLAGE" in result or "Khalkedon" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_editorial(self, mock):
        """Editorial appears when there is no comic taking up space."""
        mock.side_effect = lambda date: {**MOCK_DATA, "cartoon": None}
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "EDITOR" in result
        assert "Levent" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_contains_sunrise_sunset(self, mock):
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "Sunrise" in result
        assert "Sunset" in result

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_wide_comic_produces_valid_page(self, mock):
        """A wide comic produces a valid 66x96 page."""
        mock.side_effect = lambda date: {
            **MOCK_DATA,
            "cartoon": {**MOCK_DATA["cartoon"], "aspect_ratio": 3.0},
        }
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        assert len(lines) == 66
        assert all(len(l) == 96 for l in lines)

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_portrait_comic_produces_valid_page(self, mock):
        """A portrait comic (aspect < 0.7) uses a centered narrower box."""
        mock.side_effect = lambda date: {
            **MOCK_DATA,
            "cartoon": {**MOCK_DATA["cartoon"], "aspect_ratio": 0.5,
                        "img_width": 300, "img_height": 600},
        }
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        assert len(lines) == 66
        assert all(len(l) == 96 for l in lines)

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_all_connectors_failed_still_produces_valid_page(self, mock):
        mock.side_effect = lambda date: {k: None for k in MOCK_DATA}
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        assert len(lines) == 66
        assert all(len(line) == 96 for line in lines)


class TestTwoPassLayout:
    """Tests specific to the two-pass stretch-to-fill behavior."""

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_page_has_no_large_blank_gaps(self, mock):
        """No run of more than 3 consecutive blank lines in the page."""
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        consecutive_blanks = 0
        max_blanks = 0
        for line in lines:
            if line.strip() == "":
                consecutive_blanks += 1
                max_blanks = max(max_blanks, consecutive_blanks)
            else:
                consecutive_blanks = 0
        assert max_blanks <= 3, f"Found {max_blanks} consecutive blank lines"

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_many_otd_events_still_fills_page(self, mock):
        """With many OTD events, the page should still be exactly 66 lines."""
        mock.side_effect = lambda date: {
            **MOCK_DATA,
            "onthisday": {
                "events": [
                    {"year": 300 + i, "text": f"Event number {i} happened."}
                    for i in range(20)
                ],
            },
        }
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        assert len(lines) == 66
        assert all(len(l) == 96 for l in lines)

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_short_article_still_fills_page(self, mock):
        """Even with minimal content, the page is exactly 66 lines."""
        mock.side_effect = lambda date: {
            **MOCK_DATA,
            "onthisday": {"events": [{"year": 330, "text": "One event."}]},
        }
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        lines = result.split("\n")
        assert len(lines) == 66
        assert all(len(l) == 96 for l in lines)

    @patch("herald.compose._fetch_all", side_effect=_mock_fetch_all)
    def test_earthquakes_appear_when_present(self, mock):
        mock.side_effect = lambda date: {
            **MOCK_DATA,
            "earthquakes": {
                "quakes": [
                    {"mag": 4.1, "place": "Sea of Marmara", "time": "03:15"},
                ],
            },
        }
        result = compose_page(date=datetime.date(2026, 5, 24), edition_no=47)
        assert "SEISMIC" in result
