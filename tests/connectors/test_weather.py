from __future__ import annotations

import pytest
import httpx

from connectors.sources.weather import WeatherConnector

SAMPLE_RESPONSE = {
    "current": {
        "temperature_2m": 22.5,
        "apparent_temperature": 21.0,
        "weather_code": 3,
        "wind_speed_10m": 15.2,
        "relative_humidity_2m": 65,
    },
    "daily": {
        "sunrise": ["2026-05-24T05:32"],
        "sunset": ["2026-05-24T20:18"],
    },
}


def _mock_transport(response_json: dict, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=response_json)
    return httpx.MockTransport(handler)


class TestWeatherConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        transport = _mock_transport(SAMPLE_RESPONSE)
        connector = WeatherConnector({"transport": transport})
        result = await connector.fetch()
        await connector.close()

        assert result.connector_name == "weather"
        d = result.data
        assert d["temp_c"] == 22.5
        assert d["feels_like_c"] == 21.0
        assert d["description"] == "Overcast"
        assert d["wind_kmh"] == 15.2
        assert d["humidity_pct"] == 65
        assert d["sunrise"] == "05:32"
        assert d["sunset"] == "20:18"

    @pytest.mark.asyncio
    async def test_clear_sky_code(self):
        response = {**SAMPLE_RESPONSE, "current": {**SAMPLE_RESPONSE["current"], "weather_code": 0}}
        connector = WeatherConnector({"transport": _mock_transport(response)})
        result = await connector.fetch()
        await connector.close()
        assert result.data["description"] == "Clear sky"

    @pytest.mark.asyncio
    async def test_http_error_raises(self):
        connector = WeatherConnector({"transport": _mock_transport({}, status=500)})
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch()
        await connector.close()
