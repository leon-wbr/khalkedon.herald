import datetime
from unittest.mock import patch

import pytest

from herald import create_app
from herald.db import db as _db
from herald.models import Newsletter

MOCK_DATA = {
    "weather": {
        "temp_c": 22.5, "feels_like_c": 21.0, "description": "Clear sky",
        "wind_kmh": 12.0, "humidity_pct": 55, "sunrise": "05:32", "sunset": "20:18",
    },
    "onthisday": {"events": [{"year": 330, "text": "Constantinople is founded."}]},
    "dictionary": {
        "word": "ephemeral", "phonetic": None, "part_of_speech": "adjective",
        "definition": "Lasting for a very short time.", "example": None,
    },
    "currency": {
        "rates": {"USD": 38.55, "EUR": 42.12, "GBP": 49.88, "CHF": 44.32, "XAU": 2345.68},
        "date": "24.05.2026",
    },
    "earthquakes": None,
    "sunmoon": {
        "sunrise": "05:32", "sunset": "20:18", "solar_noon": "12:55", "moon_phase": 14.5,
    },
}


@pytest.fixture
def app():
    app = create_app(config={
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        _db.create_all()
        yield app


@pytest.fixture
def client(app):
    return app.test_client()


class TestLayoutRoute:
    @patch("herald.compose._fetch_all", return_value=MOCK_DATA)
    def test_returns_plain_text(self, mock, client):
        response = client.get("/preview/2026-05-24")
        assert response.content_type.startswith("text/plain")

    def test_existing_newsletter_served(self, client, app):
        with app.app_context():
            nl = Newsletter(
                date=datetime.date(2026, 1, 1),
                edition_no=1,
                headline="Test",
                body="stored body",
            )
            _db.session.add(nl)
            _db.session.commit()

        response = client.get("/preview/2026-01-01")
        assert response.status_code == 200
        assert response.data.decode() == "stored body"

    @patch("herald.compose._fetch_all", return_value=MOCK_DATA)
    def test_missing_past_date_composes_on_the_fly(self, mock, client):
        response = client.get("/preview/2026-05-20")
        assert response.status_code == 200
        text = response.data.decode()
        lines = text.split("\n")
        assert len(lines) == 66
        assert all(len(line) == 96 for line in lines)

    def test_future_date_returns_error(self, client):
        future = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
        response = client.get(f"/preview/{future}")
        assert response.status_code == 425
        assert "text/plain" in response.content_type
        body = response.data.decode().lower()
        assert any(word in body for word in ["patience", "scribe", "ink", "khalkedon"])

    @patch("herald.compose._fetch_all", return_value=MOCK_DATA)
    def test_defaults_to_today(self, mock, client):
        response = client.get("/preview")
        assert response.status_code == 200
        assert response.content_type.startswith("text/plain")

    def test_invalid_date_returns_400(self, client):
        response = client.get("/preview/not-a-date")
        assert response.status_code == 400
