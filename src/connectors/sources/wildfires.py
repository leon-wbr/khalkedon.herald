"""NASA FIRMS wildfire connector for Turkey."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

BBOX = "26.0,36.0,45.0,42.0"
VALID_CONFIDENCE = {"nominal", "high"}
MAX_FIRES = 10


class WildfiresConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self._map_key = config["map_key"]
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        url = (
            f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/"
            f"{self._map_key}/VIIRS_SNPP_NRT/{BBOX}/1"
        )
        resp = await self._client.get(url)
        resp.raise_for_status()

        reader = csv.DictReader(io.StringIO(resp.text))
        fires = []
        for row in reader:
            if row.get("confidence", "").strip().lower() not in VALID_CONFIDENCE:
                continue
            fires.append({
                "lat": float(row["latitude"]),
                "lon": float(row["longitude"]),
                "brightness": float(row["brightness"]),
                "acq_date": row["acq_date"],
            })

        fires.sort(key=lambda f: f["brightness"], reverse=True)

        return ConnectorResult(
            connector_name="wildfires",
            fetched_at=datetime.now(timezone.utc),
            data={"fires": fires[:MAX_FIRES]},
        )

    async def close(self) -> None:
        await self._client.aclose()
