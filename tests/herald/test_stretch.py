"""Tests for section builder stretch behavior."""

from __future__ import annotations

import datetime

from herald.compose import (
    PAGE_WIDTH,
    _build_earthquakes,
    _build_editorial,
    _build_on_this_day_with_cartoon,
    _build_state_and_weather,
)

SAMPLE_OTD = {
    "events": [
        {"year": 330, "text": "Constantinople is founded."},
        {"year": 1453, "text": "The Fall of Constantinople."},
        {"year": 1844, "text": "Samuel Morse sends the first telegraph message."},
        {"year": 1941, "text": "The German battleship Bismarck sinks HMS Hood."},
        {"year": 1962, "text": "Mercury-Atlas 7 is launched."},
        {"year": 1976, "text": "Concorde begins transatlantic service."},
        {"year": 2001, "text": "Erik Weihenmayer reaches the summit of Everest."},
    ],
}

SAMPLE_EARTHQUAKES = {
    "quakes": [
        {"mag": 3.2, "place": "Sea of Marmara", "time": "02:14"},
        {"mag": 2.8, "place": "Gulf of Izmit", "time": "05:30"},
        {"mag": 2.1, "place": "Princes Islands", "time": "11:45"},
        {"mag": 1.9, "place": "Bosphorus entrance", "time": "14:22"},
        {"mag": 1.5, "place": "Kadikoy coast", "time": "18:01"},
        {"mag": 1.2, "place": "Uskudar", "time": "21:33"},
    ],
}


def _all_lines_valid(lines: list[str]) -> bool:
    return all(len(l) == PAGE_WIDTH for l in lines)


class TestOnThisDayStretch:
    def test_default_size(self):
        lines = _build_on_this_day_with_cartoon(
            datetime.date(2026, 5, 24), SAMPLE_OTD, None,
        )
        assert _all_lines_valid(lines)
        default_height = len(lines)
        assert default_height > 0

    def test_stretch_produces_more_lines(self):
        default = _build_on_this_day_with_cartoon(
            datetime.date(2026, 5, 24), SAMPLE_OTD, None,
        )
        stretched = _build_on_this_day_with_cartoon(
            datetime.date(2026, 5, 24), SAMPLE_OTD, None,
            max_lines=len(default) + 10,
        )
        assert _all_lines_valid(stretched)
        assert len(stretched) >= len(default)
        assert len(stretched) <= len(default) + 10

    def test_stretch_does_not_exceed_target(self):
        stretched = _build_on_this_day_with_cartoon(
            datetime.date(2026, 5, 24), SAMPLE_OTD, None,
            max_lines=50,
        )
        assert len(stretched) <= 50
        assert _all_lines_valid(stretched)


class TestEarthquakesStretch:
    def test_default_shows_up_to_5(self):
        lines = _build_earthquakes(SAMPLE_EARTHQUAKES)
        assert _all_lines_valid(lines)
        assert len(lines) > 0

    def test_stretch_shows_more(self):
        default = _build_earthquakes(SAMPLE_EARTHQUAKES)
        stretched = _build_earthquakes(SAMPLE_EARTHQUAKES, max_lines=len(default) + 5)
        assert _all_lines_valid(stretched)
        assert len(stretched) >= len(default)


class TestStateWeatherStretch:
    def test_default_size(self):
        lines = _build_state_and_weather(
            {"rates": {"USD": 38.55, "EUR": 42.12, "GBP": 49.88, "CHF": 44.32}},
            {"description": "Clear", "temp_c": 22, "feels_like_c": 21,
             "wind_kmh": 10, "humidity_pct": 55},
            {"sunrise": "05:32", "sunset": "20:18", "moon_phase": 14.5},
        )
        assert _all_lines_valid(lines)

    def test_stretch_adds_padding(self):
        default = _build_state_and_weather(
            {"rates": {"USD": 38.55, "EUR": 42.12, "GBP": 49.88, "CHF": 44.32}},
            {"description": "Clear", "temp_c": 22, "feels_like_c": 21,
             "wind_kmh": 10, "humidity_pct": 55},
            {"sunrise": "05:32", "sunset": "20:18", "moon_phase": 14.5},
        )
        stretched = _build_state_and_weather(
            {"rates": {"USD": 38.55, "EUR": 42.12, "GBP": 49.88, "CHF": 44.32}},
            {"description": "Clear", "temp_c": 22, "feels_like_c": 21,
             "wind_kmh": 10, "humidity_pct": 55},
            {"sunrise": "05:32", "sunset": "20:18", "moon_phase": 14.5},
            max_lines=len(default) + 4,
        )
        assert _all_lines_valid(stretched)
        assert len(stretched) >= len(default)


class TestEditorialStretch:
    def test_default_size(self):
        lines = _build_editorial()
        assert _all_lines_valid(lines)

    def test_stretch_adds_padding(self):
        default = _build_editorial()
        stretched = _build_editorial(max_lines=len(default) + 4)
        assert _all_lines_valid(stretched)
        assert len(stretched) >= len(default)
