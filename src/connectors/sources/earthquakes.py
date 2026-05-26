"""USGS earthquake connector for the Marmara region."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
MIN_LAT, MAX_LAT = 39.5, 41.5
MIN_LON, MAX_LON = 26.0, 31.0
MIN_MAG = 2.0
MAX_EVENTS = 10


class EarthquakesConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        now = datetime.now(timezone.utc)
        start = now - timedelta(hours=24)

        resp = await self._client.get(URL, params={
            "format": "geojson",
            "starttime": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "minmagnitude": MIN_MAG,
            "minlatitude": MIN_LAT,
            "maxlatitude": MAX_LAT,
            "minlongitude": MIN_LON,
            "maxlongitude": MAX_LON,
        })
        resp.raise_for_status()
        body = resp.json()

        features = body.get("features", [])
        sorted_features = sorted(features, key=lambda f: f["properties"]["mag"], reverse=True)

        quakes = [
            {
                "mag": f["properties"]["mag"],
                "place": f["properties"]["place"],
                "time": datetime.fromtimestamp(
                    f["properties"]["time"] / 1000, tz=timezone.utc
                ).strftime("%H:%M UTC"),
            }
            for f in sorted_features[:MAX_EVENTS]
        ]

        return ConnectorResult(
            connector_name="earthquakes",
            fetched_at=now,
            data={"quakes": quakes},
        )

    async def close(self) -> None:
        await self._client.aclose()
