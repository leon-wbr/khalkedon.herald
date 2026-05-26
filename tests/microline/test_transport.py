from pathlib import Path

import pytest

from microline.transport import (
    DeviceTransport,
    FileTransport,
    MemoryTransport,
    PrinterConnectionError,
)


class TestMemoryTransport:
    def test_write_and_read_back(self):
        t = MemoryTransport()
        t.write(b"hello")
        t.write(b" world")
        assert t.getvalue() == b"hello world"

    def test_flush_is_noop(self):
        t = MemoryTransport()
        t.write(b"data")
        t.flush()
        assert t.getvalue() == b"data"

    def test_context_manager(self):
        with MemoryTransport() as t:
            t.write(b"inside")
        assert t.getvalue() == b"inside"


class TestFileTransport:
    def test_writes_bytes_to_file(self, tmp_path: Path):
        path = tmp_path / "output.bin"
        with FileTransport(path) as t:
            t.write(b"\x1b@")
            t.write(b"hello")
        assert path.read_bytes() == b"\x1b@hello"


class TestDeviceTransport:
    def test_missing_device_raises_connection_error(self):
        with pytest.raises(PrinterConnectionError, match="not found"):
            DeviceTransport("/dev/nonexistent/printer999")
