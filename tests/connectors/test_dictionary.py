from __future__ import annotations

import pytest
import httpx

from connectors.sources.dictionary import DictionaryConnector, WORDS

SAMPLE_RESPONSE = [
    {
        "word": "ephemeral",
        "phonetic": "/ɪˈfɛm.ər.əl/",
        "meanings": [
            {
                "partOfSpeech": "adjective",
                "definitions": [
                    {
                        "definition": "Lasting for a very short time.",
                        "example": "Fashions are ephemeral.",
                    }
                ],
            }
        ],
    }
]


def _mock_transport(response_json: list | dict, status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=response_json)
    return httpx.MockTransport(handler)


class TestDictionaryConnector:
    @pytest.mark.asyncio
    async def test_happy_path(self):
        connector = DictionaryConnector({"transport": _mock_transport(SAMPLE_RESPONSE)})
        result = await connector.fetch(day_of_year=1)
        await connector.close()

        assert result.connector_name == "dictionary"
        d = result.data
        assert d["word"] == WORDS[1 % len(WORDS)]
        assert d["definition"] == "Lasting for a very short time."
        assert d["part_of_speech"] == "adjective"
        assert d["phonetic"] == "/ɪˈfɛm.ər.əl/"
        assert d["example"] == "Fashions are ephemeral."

    @pytest.mark.asyncio
    async def test_api_failure_returns_fallback(self):
        connector = DictionaryConnector({"transport": _mock_transport({}, status=404)})
        result = await connector.fetch(day_of_year=1)
        await connector.close()

        d = result.data
        assert d["word"] == WORDS[1 % len(WORDS)]
        assert d["definition"] == "A word worthy of further inquiry."
        assert d["phonetic"] is None

    @pytest.mark.asyncio
    async def test_word_list_has_entries(self):
        assert len(WORDS) >= 100

    @pytest.mark.asyncio
    async def test_day_wraps_around(self):
        connector = DictionaryConnector({"transport": _mock_transport(SAMPLE_RESPONSE)})
        result1 = await connector.fetch(day_of_year=0)
        await connector.close()

        connector2 = DictionaryConnector({"transport": _mock_transport(SAMPLE_RESPONSE)})
        result2 = await connector2.fetch(day_of_year=len(WORDS))
        await connector2.close()

        assert result1.data["word"] == result2.data["word"]
