import asyncio
from dataclasses import dataclass, field
from typing import Any

from .base import Connector, ConnectorResult, ConnectorError, ErrorPolicy

@dataclass
class ConnectorSpec:
    name: str
    connector: Connector
    error_policy: ErrorPolicy
    params: dict[str, Any] = field(default_factory=dict)

async def run_connectors(
    specs: list[ConnectorSpec],
) -> list[ConnectorResult | ConnectorError]:
    """Run all connectors concurrently. Returns results in spec order."""

    async def _run_one(spec: ConnectorSpec) -> ConnectorResult | ConnectorError:
        try:
            return await spec.connector.fetch(**spec.params)
        except Exception as exc:
            if spec.error_policy == ErrorPolicy.ABORT:
                raise
            return ConnectorError(
                connector_name=spec.name,
                error=str(exc),
                policy=spec.error_policy,
            )
        finally:
            await spec.connector.close()

    tasks = [asyncio.create_task(_run_one(s)) for s in specs]
    return list(await asyncio.gather(*tasks))
