"""Open-Meteo weather connector for Kadıköy, Istanbul."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

LAT = 40.99
LON = 29.02

WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Light showers",
    82: "Heavy showers",
    85: "Light snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with light hail",
    99: "Thunderstorm with heavy hail",
}

URL = "https://api.open-meteo.com/v1/forecast"

PARAMS = {
    "latitude": LAT,
    "longitude": LON,
    "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
    "daily": "sunrise,sunset",
    "timezone": "Europe/Istanbul",
    "forecast_days": 1,
}


class WeatherConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        resp = await self._client.get(URL, params=PARAMS)
        resp.raise_for_status()
        body = resp.json()

        current = body["current"]
        daily = body["daily"]
        code = current["weather_code"]

        return ConnectorResult(
            connector_name="weather",
            fetched_at=datetime.now(timezone.utc),
            data={
                "temp_c": current["temperature_2m"],
                "feels_like_c": current["apparent_temperature"],
                "description": WMO_CODES.get(code, f"Code {code}"),
                "wind_kmh": current["wind_speed_10m"],
                "humidity_pct": current["relative_humidity_2m"],
                "sunrise": daily["sunrise"][0].split("T")[1],
                "sunset": daily["sunset"][0].split("T")[1],
            },
        )

    async def close(self) -> None:
        await self._client.aclose()
