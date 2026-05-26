from __future__ import annotations

import pytest
import httpx

from connectors.sources.currency import CurrencyConnector

SAMPLE_XML = b"""\
<?xml version="1.0" encoding="ISO-8859-9"?>
<Tarih_Date Tarih="24.05.2026" Date="05/24/2026">
  <Currency CrossOrder="0" Kod="USD" CurrencyCode="USD">
    <Unit>1</Unit>
    <ForexBuying>38.5532</ForexBuying>
    <ForexSelling>38.6353</ForexSelling>
  </Currency>
  <Currency CrossOrder="1" Kod="EUR" CurrencyCode="EUR">
    <Unit>1</Unit>
    <ForexBuying>42.1234</ForexBuying>
    <ForexSelling>42.2345</ForexSelling>
  </Currency>
  <Currency CrossOrder="2" Kod="GBP" CurrencyCode="GBP">
    <Unit>1</Unit>
    <ForexBuying>49.8765</ForexBuying>
    <ForexSelling>49.9876</ForexSelling>
  </Currency>
  <Currency CrossOrder="3" Kod="CHF" CurrencyCode="CHF">
    <Unit>1</Unit>
    <ForexBuying>44.3210</ForexBuying>
    <ForexSelling>44.4321</ForexSelling>
  </Currency>
  <Currency CrossOrder="9" Kod="XAU" CurrencyCode="XAU">
    <Unit>1</Unit>
    <ForexBuying>2345.6789</ForexBuying>
    <ForexSelling>2350.1234</ForexSelling>
  </Currency>
</Tarih_Date>
"""


def _mock_transport(content: bytes, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status, content=content,
            headers={"Content-Type": "application/xml; charset=ISO-8859-9"},
        )
    return httpx.MockTransport(handler)


class TestCurrencyConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = CurrencyConnector({"transport": _mock_transport(SAMPLE_XML)})
        result = await connector.fetch()
        await connector.close()

        assert result.connector_name == "currency"
        rates = result.data["rates"]
        assert rates["USD"] == pytest.approx(38.5532)
        assert rates["EUR"] == pytest.approx(42.1234)
        assert rates["GBP"] == pytest.approx(49.8765)
        assert rates["CHF"] == pytest.approx(44.3210)
        assert rates["XAU"] == pytest.approx(2345.6789)
        assert result.data["date"] == "24.05.2026"

    @pytest.mark.asyncio
    async def test_http_error_raises(self):
        connector = CurrencyConnector({"transport": _mock_transport(b"", status=500)})
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch()
        await connector.close()

    @pytest.mark.asyncio
    async def test_missing_currency_skipped(self):
        xml = b"""\
<?xml version="1.0" encoding="ISO-8859-9"?>
<Tarih_Date Tarih="24.05.2026" Date="05/24/2026">
  <Currency Kod="USD" CurrencyCode="USD">
    <ForexBuying>38.5532</ForexBuying>
  </Currency>
</Tarih_Date>
"""
        connector = CurrencyConnector({"transport": _mock_transport(xml)})
        result = await connector.fetch()
        await connector.close()
        assert "USD" in result.data["rates"]
        assert "EUR" not in result.data["rates"]
