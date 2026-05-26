"""Sun and moon data via the astral library — no network calls."""

from __future__ import annotations

import datetime
from typing import Any

from astral import LocationInfo
from astral.moon import phase as moon_phase
from astral.sun import sun

from connectors.base import Connector, ConnectorResult

KADIKOY = LocationInfo(
    name="Kadıköy",
    region="Istanbul",
    timezone="Europe/Istanbul",
    latitude=40.99,
    longitude=29.02,
)


class SunMoonConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)

    async def fetch(self, **params: Any) -> ConnectorResult:
        date = params.get("date", datetime.date.today())
        s = sun(KADIKOY.observer, date=date, tzinfo=KADIKOY.timezone)

        def fmt(dt: datetime.datetime) -> str:
            return dt.strftime("%H:%M")

        return ConnectorResult(
            connector_name="sunmoon",
            fetched_at=datetime.datetime.now(datetime.timezone.utc),
            data={
                "sunrise": fmt(s["sunrise"]),
                "sunset": fmt(s["sunset"]),
                "solar_noon": fmt(s["noon"]),
                "moon_phase": moon_phase(date),
            },
        )
