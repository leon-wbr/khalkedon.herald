from __future__ import annotations

import pytest
import httpx

from connectors.sources.earthquakes import EarthquakesConnector

SAMPLE_RESPONSE = {
    "features": [
        {"properties": {"mag": 3.2, "place": "15 km NE of Kadıköy", "time": 1748044800000}},
        {"properties": {"mag": 2.1, "place": "Sea of Marmara", "time": 1748041200000}},
        {"properties": {"mag": 4.5, "place": "Bursa", "time": 1748048400000}},
    ]
}


def _mock_transport(response_json: dict, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=response_json)
    return httpx.MockTransport(handler)


class TestEarthquakesConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = EarthquakesConnector({"transport": _mock_transport(SAMPLE_RESPONSE)})
        result = await connector.fetch()
        await connector.close()

        assert result.connector_name == "earthquakes"
        quakes = result.data["quakes"]
        assert len(quakes) == 3
        assert quakes[0]["mag"] == 4.5
        assert quakes[1]["mag"] == 3.2
        assert quakes[2]["mag"] == 2.1

    @pytest.mark.asyncio
    async def test_empty_features(self):
        connector = EarthquakesConnector({"transport": _mock_transport({"features": []})})
        result = await connector.fetch()
        await connector.close()
        assert result.data["quakes"] == []

    @pytest.mark.asyncio
    async def test_limits_to_10(self):
        features = [
            {"properties": {"mag": float(i), "place": f"Place {i}", "time": 1748044800000}}
            for i in range(15)
        ]
        connector = EarthquakesConnector({"transport": _mock_transport({"features": features})})
        result = await connector.fetch()
        await connector.close()
        assert len(result.data["quakes"]) == 10

    @pytest.mark.asyncio
    async def test_http_error_raises(self):
        connector = EarthquakesConnector({"transport": _mock_transport({}, status=500)})
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch()
        await connector.close()
