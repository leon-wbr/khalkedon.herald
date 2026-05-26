from __future__ import annotations

import struct

import pytest
import httpx

from connectors.sources.cartoon import CartoonConnector, _png_dimensions

SAMPLE_META = {
    "num": 3000,
    "title": "Test Comic",
    "alt": "A witty alt text",
    "img": "https://imgs.xkcd.com/comics/test.png",
}


def _make_fake_png(width: int, height: int) -> bytes:
    """Build minimal bytes that pass _png_dimensions: PNG sig + IHDR with w/h."""
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr_type = b"\x00\x00\x00\rIHDR"
    dims = struct.pack(">II", width, height)
    # Pad rest of IHDR (bit depth, color type, etc.)
    rest = b"\x08\x02\x00\x00\x00"
    return sig + ihdr_type + dims + rest


FAKE_PNG_WIDE = _make_fake_png(740, 320)   # landscape
FAKE_PNG_TALL = _make_fake_png(320, 640)   # portrait
FAKE_PNG_SQUARE = _make_fake_png(400, 400) # square


def _mock_transport(img_bytes: bytes = FAKE_PNG_WIDE) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if "info.0.json" in str(request.url):
            return httpx.Response(200, json=SAMPLE_META)
        elif "test.png" in str(request.url):
            return httpx.Response(200, content=img_bytes)
        return httpx.Response(404)
    return httpx.MockTransport(handler)


class TestPngDimensions:
    def test_reads_width_and_height(self):
        w, h = _png_dimensions(FAKE_PNG_WIDE)
        assert w == 740
        assert h == 320

    def test_invalid_png_raises(self):
        with pytest.raises(ValueError, match="Not a valid PNG"):
            _png_dimensions(b"not a png")

    def test_too_short_raises(self):
        with pytest.raises(ValueError):
            _png_dimensions(b"\x89PNG")


class TestCartoonConnector:
    @pytest.mark.asyncio
    async def test_happy_path_wide(self):
        connector = CartoonConnector({"transport": _mock_transport(FAKE_PNG_WIDE)})
        result = await connector.fetch()
        await connector.close()

        d = result.data
        assert d["title"] == "Test Comic"
        assert d["alt"] == "A witty alt text"
        assert d["img_width"] == 740
        assert d["img_height"] == 320
        assert d["aspect_ratio"] == pytest.approx(740 / 320)

    @pytest.mark.asyncio
    async def test_tall_image(self):
        connector = CartoonConnector({"transport": _mock_transport(FAKE_PNG_TALL)})
        result = await connector.fetch()
        await connector.close()

        d = result.data
        assert d["img_width"] == 320
        assert d["img_height"] == 640
        assert d["aspect_ratio"] == pytest.approx(0.5)

    @pytest.mark.asyncio
    async def test_non_png_falls_back(self):
        """Non-PNG image (e.g. JPEG) falls back to 0,0 dimensions."""
        fake_jpg = b"\xff\xd8\xff\xe0some jpeg data"

        def handler(request: httpx.Request) -> httpx.Response:
            if "info.0.json" in str(request.url):
                return httpx.Response(200, json=SAMPLE_META)
            return httpx.Response(200, content=fake_jpg)

        connector = CartoonConnector({"transport": httpx.MockTransport(handler)})
        result = await connector.fetch()
        await connector.close()

        assert result.data["img_width"] == 0
        assert result.data["img_height"] == 0
        assert result.data["aspect_ratio"] == 1.0

    @pytest.mark.asyncio
    async def test_meta_http_error_raises(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(500)
        connector = CartoonConnector({"transport": httpx.MockTransport(handler)})
        with pytest.raises(httpx.HTTPStatusError):
            await connector.fetch()
        await connector.close()
