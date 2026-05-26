from __future__ import annotations

import datetime

import pytest

from connectors.sources.sunmoon import SunMoonConnector


class TestSunMoonConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = SunMoonConnector({})
        result = await connector.fetch(date=datetime.date(2026, 6, 21))

        assert result.connector_name == "sunmoon"
        d = result.data
        assert "sunrise" in d
        assert "sunset" in d
        assert "solar_noon" in d
        assert "moon_phase" in d
        assert d["sunrise"] < "06:00"
        assert d["sunset"] > "20:00"

    @pytest.mark.asyncio
    async def test_winter_day(self):
        connector = SunMoonConnector({})
        result = await connector.fetch(date=datetime.date(2026, 12, 21))

        d = result.data
        assert d["sunrise"] > "07:00"
        assert d["sunset"] < "18:00"

    @pytest.mark.asyncio
    async def test_moon_phase_is_float(self):
        connector = SunMoonConnector({})
        result = await connector.fetch(date=datetime.date(2026, 5, 24))
        assert isinstance(result.data["moon_phase"], float)
