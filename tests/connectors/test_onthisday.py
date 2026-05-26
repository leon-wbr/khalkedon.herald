from __future__ import annotations

import pytest
import httpx

from connectors.sources.onthisday import OnThisDayConnector

SAMPLE_RESPONSE = {
    "selected": [
        {"year": 1844, "text": "Samuel Morse sends the first telegraph message."},
        {"year": 1941, "text": "The German battleship Bismarck sinks HMS Hood."},
        {"year": 1962, "text": "Mercury-Atlas 7 is launched."},
        {"year": 330, "text": "Constantinople is founded."},
        {"year": 2001, "text": "Erik Weihenmayer reaches the summit of Everest."},
        {"year": 1543, "text": "Nicolaus Copernicus publishes De revolutionibus."},
        {"year": 1819, "text": "Queen Victoria is born."},
        {"year": 1976, "text": "Concorde begins transatlantic service."},
        {"year": 1988, "text": "Something else happens."},
        {"year": 1999, "text": "Another event occurs."},
    ],
}


def _mock_transport(response_json: dict, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=response_json)
    return httpx.MockTransport(handler)


class TestOnThisDayConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = OnThisDayConnector({"transport": _mock_transport(SAMPLE_RESPONSE)})
        result = await connector.fetch(month=5, day=24)
        await connector.close()

        assert result.connector_name == "onthisday"
        events = result.data["events"]
        assert len(events) == 10
        years = [e["year"] for e in events]
        assert years == sorted(years)

    @pytest.mark.asyncio
    async def test_returns_all_events(self):
        connector = OnThisDayConnector({"transport": _mock_transport(SAMPLE_RESPONSE)})
        result = await connector.fetch(month=5, day=24)
        await connector.close()
        assert len(result.data["events"]) == 10

    @pytest.mark.asyncio
    async def test_empty_response(self):
        connector = OnThisDayConnector({"transport": _mock_transport({"selected": []})})
        result = await connector.fetch(month=1, day=1)
        await connector.close()
        assert result.data["events"] == []

    @pytest.mark.asyncio
    async def test_http_error_raises(self):
        connector = OnThisDayConnector({"transport": _mock_transport({}, status=500)})
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch(month=1, day=1)
        await connector.close()
