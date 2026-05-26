from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from connectors.base import Connector, ConnectorError, ConnectorResult, ErrorPolicy


# -- stub connector --------------------------------------------------------


class StubConnector(Connector):
    """Minimal concrete subclass for testing."""

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.config = config

    async def fetch(self, **params: Any) -> ConnectorResult:
        return ConnectorResult(
            connector_name="stub",
            fetched_at=datetime.now(timezone.utc),
            data=params,
        )


# -- ErrorPolicy -----------------------------------------------------------


class TestErrorPolicy:
    def test_members(self):
        assert ErrorPolicy.SKIP.value is not None
        assert ErrorPolicy.PLACEHOLDER.value is not None
        assert ErrorPolicy.ABORT.value is not None

    def test_all_values_distinct(self):
        values = [e.value for e in ErrorPolicy]
        assert len(values) == len(set(values))


# -- ConnectorResult -------------------------------------------------------


class TestConnectorResult:
    def test_create(self):
        now = datetime.now(timezone.utc)
        result = ConnectorResult(connector_name="test", fetched_at=now, data={"key": "val"})
        assert result.connector_name == "test"
        assert result.fetched_at == now
        assert result.data == {"key": "val"}


# -- ConnectorError --------------------------------------------------------


class TestConnectorError:
    def test_create(self):
        err = ConnectorError(
            connector_name="broken",
            error="timeout",
            policy=ErrorPolicy.SKIP,
        )
        assert err.connector_name == "broken"
        assert err.error == "timeout"
        assert err.policy is ErrorPolicy.SKIP


# -- Connector ABC ---------------------------------------------------------


class TestConnectorABC:
    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            Connector({})  # type: ignore[abstract]

    def test_concrete_subclass_instantiation(self):
        conn = StubConnector({"url": "http://example.com"})
        assert conn.config == {"url": "http://example.com"}

    @pytest.mark.asyncio
    async def test_fetch(self):
        conn = StubConnector({"url": "http://example.com"})
        result = await conn.fetch(q="hello")
        assert isinstance(result, ConnectorResult)
        assert result.data == {"q": "hello"}

    @pytest.mark.asyncio
    async def test_close_default_is_noop(self):
        conn = StubConnector({})
        await conn.close()  # should not raise
