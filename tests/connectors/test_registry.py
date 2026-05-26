from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock

import pytest

from connectors.base import Connector, ConnectorError, ConnectorResult, ErrorPolicy
from connectors.registry import ConnectorSpec, run_connectors


# -- helpers ---------------------------------------------------------------


class SuccessConnector(Connector):
    """Returns a fixed value from fetch()."""

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.name = config["name"]
        self.closed = False

    async def fetch(self, **params: Any) -> ConnectorResult:
        return ConnectorResult(
            connector_name=self.name,
            fetched_at=datetime.now(timezone.utc),
            data={"params": params},
        )

    async def close(self) -> None:
        self.closed = True


class FailingConnector(Connector):
    """Always raises from fetch()."""

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.closed = False

    async def fetch(self, **params: Any) -> ConnectorResult:
        raise RuntimeError("boom")

    async def close(self) -> None:
        self.closed = True


class ParamCapture(Connector):
    """Captures whatever params are passed to fetch()."""

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        self.captured_params: dict[str, Any] | None = None

    async def fetch(self, **params: Any) -> ConnectorResult:
        self.captured_params = params
        return ConnectorResult(
            connector_name="capture",
            fetched_at=datetime.now(timezone.utc),
            data=params,
        )


# -- tests -----------------------------------------------------------------


class TestRunConnectors:
    @pytest.mark.asyncio
    async def test_successful_run_returns_results_in_order(self):
        connectors = [SuccessConnector({"name": f"c{i}"}) for i in range(3)]
        specs = [
            ConnectorSpec(name=f"c{i}", connector=c, error_policy=ErrorPolicy.SKIP)
            for i, c in enumerate(connectors)
        ]

        results = await run_connectors(specs)

        assert len(results) == 3
        for i, r in enumerate(results):
            assert isinstance(r, ConnectorResult)
            assert r.connector_name == f"c{i}"

    @pytest.mark.asyncio
    async def test_skip_policy_returns_connector_error(self):
        ok = SuccessConnector({"name": "ok"})
        bad = FailingConnector({})
        specs = [
            ConnectorSpec(name="ok", connector=ok, error_policy=ErrorPolicy.SKIP),
            ConnectorSpec(name="bad", connector=bad, error_policy=ErrorPolicy.SKIP),
        ]

        results = await run_connectors(specs)

        assert isinstance(results[0], ConnectorResult)
        assert isinstance(results[1], ConnectorError)
        assert results[1].connector_name == "bad"
        assert results[1].policy is ErrorPolicy.SKIP

    @pytest.mark.asyncio
    async def test_placeholder_policy_returns_connector_error_with_placeholder(self):
        bad = FailingConnector({})
        specs = [
            ConnectorSpec(
                name="bad", connector=bad, error_policy=ErrorPolicy.PLACEHOLDER
            ),
        ]

        results = await run_connectors(specs)

        assert len(results) == 1
        assert isinstance(results[0], ConnectorError)
        assert results[0].policy is ErrorPolicy.PLACEHOLDER

    @pytest.mark.asyncio
    async def test_abort_policy_raises(self):
        bad = FailingConnector({})
        specs = [
            ConnectorSpec(name="bad", connector=bad, error_policy=ErrorPolicy.ABORT),
        ]

        with pytest.raises(RuntimeError, match="boom"):
            await run_connectors(specs)

    @pytest.mark.asyncio
    async def test_close_called_on_every_connector(self):
        ok = SuccessConnector({"name": "ok"})
        bad = FailingConnector({})
        specs = [
            ConnectorSpec(name="ok", connector=ok, error_policy=ErrorPolicy.SKIP),
            ConnectorSpec(name="bad", connector=bad, error_policy=ErrorPolicy.SKIP),
        ]

        await run_connectors(specs)

        assert ok.closed is True
        assert bad.closed is True

    @pytest.mark.asyncio
    async def test_close_called_even_on_abort(self):
        bad = FailingConnector({})
        specs = [
            ConnectorSpec(name="bad", connector=bad, error_policy=ErrorPolicy.ABORT),
        ]

        with pytest.raises(RuntimeError):
            await run_connectors(specs)

        assert bad.closed is True

    @pytest.mark.asyncio
    async def test_params_passed_through_to_fetch(self):
        capture = ParamCapture({})
        specs = [
            ConnectorSpec(
                name="capture",
                connector=capture,
                error_policy=ErrorPolicy.SKIP,
                params={"query": "test", "limit": 10},
            ),
        ]

        await run_connectors(specs)

        assert capture.captured_params == {"query": "test", "limit": 10}
