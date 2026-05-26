"""Pluggable transports for sending bytes to a printer or test sink."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Protocol, runtime_checkable


class PrinterConnectionError(Exception):
    """Raised when a printer device cannot be opened."""


@runtime_checkable
class Transport(Protocol):
    """Interface for byte output destinations."""

    def write(self, data: bytes) -> None: ...
    def flush(self) -> None: ...
    def close(self) -> None: ...


class MemoryTransport:
    """In-memory transport for testing. Wraps io.BytesIO."""

    def __init__(self) -> None:
        self._buffer = io.BytesIO()

    def write(self, data: bytes) -> None:
        self._buffer.write(data)

    def flush(self) -> None:
        self._buffer.flush()

    def close(self) -> None:
        pass  # keep buffer readable after close

    def getvalue(self) -> bytes:
        """Return all bytes written so far."""
        return self._buffer.getvalue()

    def __enter__(self) -> MemoryTransport:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class FileTransport:
    """Writes the byte stream to a regular file (dry-run / debugging)."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._file = open(self._path, "wb")

    def write(self, data: bytes) -> None:
        self._file.write(data)

    def flush(self) -> None:
        self._file.flush()

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> FileTransport:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class DeviceTransport:
    """Writes to a USB device file (e.g. /dev/usb/lp0)."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        try:
            self._file = open(self._path, "wb", buffering=0)
        except FileNotFoundError:
            raise PrinterConnectionError(
                f"Printer device not found: {self._path}"
            ) from None
        except PermissionError:
            raise PrinterConnectionError(
                f"Permission denied opening printer device: {self._path}. "
                f"Try running with sudo or adding your user to the lp group."
            ) from None

    def write(self, data: bytes) -> None:
        self._file.write(data)

    def flush(self) -> None:
        self._file.flush()

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> DeviceTransport:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
