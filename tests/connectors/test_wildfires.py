from __future__ import annotations

import pytest
import httpx

from connectors.sources.wildfires import WildfiresConnector

SAMPLE_CSV = (
    "latitude,longitude,brightness,acq_date,acq_time,confidence\n"
    "39.12,28.45,320.5,2026-05-24,0130,nominal\n"
    "40.50,30.10,280.3,2026-05-24,0145,low\n"
    "37.80,29.60,450.1,2026-05-24,0200,high\n"
)


def _mock_transport(content: str, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, text=content)
    return httpx.MockTransport(handler)


class TestWildfiresConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = WildfiresConnector({
            "transport": _mock_transport(SAMPLE_CSV),
            "map_key": "test-key",
        })
        result = await connector.fetch()
        await connector.close()

        assert result.connector_name == "wildfires"
        fires = result.data["fires"]
        assert len(fires) == 2
        assert fires[0]["brightness"] == 450.1
        assert fires[1]["brightness"] == 320.5

    @pytest.mark.asyncio
    async def test_empty_csv(self):
        csv_data = "latitude,longitude,brightness,acq_date,acq_time,confidence\n"
        connector = WildfiresConnector({
            "transport": _mock_transport(csv_data),
            "map_key": "test-key",
        })
        result = await connector.fetch()
        await connector.close()
        assert result.data["fires"] == []

    @pytest.mark.asyncio
    async def test_http_error_raises(self):
        connector = WildfiresConnector({
            "transport": _mock_transport("", status=500),
            "map_key": "test-key",
        })
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch()
        await connector.close()
