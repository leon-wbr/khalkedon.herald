"""İBB CKAN reservoir data connector."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

BASE_URL = "https://data.ibb.gov.tr/api/3/action/datastore_search"


class ReservoirsConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self._resource_id = config["resource_id"]
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        resp = await self._client.get(
            BASE_URL,
            params={
                "resource_id": self._resource_id,
                "sort": "date desc",
                "limit": 1,
            },
        )
        resp.raise_for_status()
        body = resp.json()
        records = body["result"]["records"]
        if not records:
            raise ValueError("No reservoir data returned")

        record = records[0]
        return ConnectorResult(
            connector_name="reservoirs",
            fetched_at=datetime.now(timezone.utc),
            data={
                "fill_pct": float(record["dam_fill_percentage"]),
                "date": record["date"],
            },
        )

    async def close(self) -> None:
        await self._client.aclose()
