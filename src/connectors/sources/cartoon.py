"""xkcd cartoon connector — fetches metadata and image bytes."""

from __future__ import annotations

import struct
from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult


def _png_dimensions(data: bytes) -> tuple[int, int]:
    """Read width and height from a PNG header. Returns (width, height).

    PNG spec: bytes 0-7 are the signature, bytes 8-15 are the IHDR chunk
    length + type, bytes 16-19 are width (big-endian u32), bytes 20-23 are
    height (big-endian u32).
    """
    if len(data) < 24 or data[:4] != b"\x89PNG":
        raise ValueError("Not a valid PNG")
    width, height = struct.unpack(">II", data[16:24])
    return width, height

META_URL = "https://xkcd.com/info.0.json"


class CartoonConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        meta_resp = await self._client.get(META_URL)
        meta_resp.raise_for_status()
        meta = meta_resp.json()

        img_resp = await self._client.get(meta["img"])
        img_resp.raise_for_status()

        img_bytes = img_resp.content

        try:
            img_w, img_h = _png_dimensions(img_bytes)
            aspect = img_w / img_h if img_h else 1.0
        except (ValueError, struct.error):
            img_w, img_h, aspect = 0, 0, 1.0

        return ConnectorResult(
            connector_name="cartoon",
            fetched_at=datetime.now(timezone.utc),
            data={
                "title": meta["title"],
                "alt": meta["alt"],
                "img_url": meta["img"],
                "img_bytes": img_bytes,
                "img_width": img_w,
                "img_height": img_h,
                "aspect_ratio": aspect,
            },
        )

    async def close(self) -> None:
        await self._client.aclose()
