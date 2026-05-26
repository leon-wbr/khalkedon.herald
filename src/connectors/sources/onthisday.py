"""Wikipedia 'On This Day' connector."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

BASE_URL = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected"


class OnThisDayConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        month = params["month"]
        day = params["day"]
        url = f"{BASE_URL}/{month:02d}/{day:02d}"
        resp = await self._client.get(url)
        resp.raise_for_status()
        body = resp.json()

        raw_events = body.get("selected", [])
        sorted_events = sorted(raw_events, key=lambda e: e.get("year", 0))

        events = [
            {"year": e["year"], "text": e["text"].replace(" (pictured)", "")}
            for e in sorted_events
        ]

        return ConnectorResult(
            connector_name="onthisday",
            fetched_at=datetime.now(timezone.utc),
            data={"events": events},
        )

    async def close(self) -> None:
        await self._client.aclose()
