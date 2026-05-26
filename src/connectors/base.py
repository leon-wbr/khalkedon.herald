from enum import Enum
from dataclasses import dataclass
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class ErrorPolicy(Enum):
    SKIP = "skip"
    PLACEHOLDER = "placeholder"
    ABORT = "abort"


@dataclass
class ConnectorResult:
    connector_name: str
    fetched_at: datetime
    data: Any


@dataclass
class ConnectorError:
    connector_name: str
    error: str
    policy: ErrorPolicy


class Connector(ABC):
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config

    @abstractmethod
    async def fetch(self, **params: Any) -> ConnectorResult: ...

    async def close(self) -> None:
        pass
