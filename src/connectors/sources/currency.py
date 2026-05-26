"""TCMB currency rates connector."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

URL = "https://www.tcmb.gov.tr/kurlar/today.xml"
WANTED = {"USD", "EUR", "GBP", "CHF", "XAU"}


class CurrencyConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        resp = await self._client.get(URL)
        resp.raise_for_status()
        content = resp.content.decode("iso-8859-9")
        root = ET.fromstring(content)
        date_str = root.attrib.get("Tarih", "")

        rates: dict[str, float] = {}
        for currency in root.findall("Currency"):
            code = currency.attrib.get("Kod", "")
            if code not in WANTED:
                continue
            buying_el = currency.find("ForexBuying")
            if buying_el is not None and buying_el.text and buying_el.text.strip():
                rates[code] = float(buying_el.text.strip())

        return ConnectorResult(
            connector_name="currency",
            fetched_at=datetime.now(timezone.utc),
            data={"rates": rates, "date": date_str},
        )

    async def close(self) -> None:
        await self._client.aclose()
