from __future__ import annotations

import pytest
import httpx

from connectors.sources.reservoirs import ReservoirsConnector

SAMPLE_RESPONSE = {
    "success": True,
    "result": {
        "records": [{"date": "2026-05-24", "dam_fill_percentage": 67.8}],
    },
}


def _mock_transport(response_json: dict, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "resource_id=test-resource-123" in str(request.url)
        return httpx.Response(status, json=response_json)
    return httpx.MockTransport(handler)


class TestReservoirsConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = ReservoirsConnector({
            "transport": _mock_transport(SAMPLE_RESPONSE),
            "resource_id": "test-resource-123",
        })
        result = await connector.fetch()
        await connector.close()

        assert result.connector_name == "reservoirs"
        assert result.data["fill_pct"] == pytest.approx(67.8)
        assert result.data["date"] == "2026-05-24"

    @pytest.mark.asyncio
    async def test_empty_records_raises(self):
        empty = {"success": True, "result": {"records": []}}
        connector = ReservoirsConnector({
            "transport": _mock_transport(empty),
            "resource_id": "test-resource-123",
        })
        with pytest.raises(ValueError, match="No reservoir"):
            await connector.fetch()
        await connector.close()

    @pytest.mark.asyncio
    async def test_http_error_raises(self):
        connector = ReservoirsConnector({
            "transport": _mock_transport({}, status=500),
            "resource_id": "test-resource-123",
        })
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch()
        await connector.close()
