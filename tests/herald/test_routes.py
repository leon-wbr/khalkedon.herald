import pytest

from herald import create_app
from herald.db import db as _db
from herald.models.submission import DISPATCH_MIN_CHARS, DISPATCH_MAX_CHARS


@pytest.fixture
def app():
    app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "TESTING": True})
    with app.app_context():
        _db.create_all()
        yield app


@pytest.fixture
def client(app):
    return app.test_client()


def _short_body():
    return "x" * (DISPATCH_MIN_CHARS - 1)


def _dispatch_body():
    return "A" * DISPATCH_MIN_CHARS


def _feature_body():
    return "B" * (DISPATCH_MAX_CHARS + 1)


class TestGetSubmit:
    def test_returns_200(self, client):
        resp = client.get("/submit")
        assert resp.status_code == 200
        assert b"Your words" in resp.data


class TestPostSubmitForm:
    def test_valid_dispatch(self, client):
        resp = client.post("/submit", data={"body": _dispatch_body()})
        assert resp.status_code == 200
        assert b"dispatch has joined the pool" in resp.data

    def test_valid_feature(self, client):
        resp = client.post("/submit", data={"body": _feature_body()})
        assert resp.status_code == 200
        assert b"feature candidate" in resp.data

    def test_too_short_body(self, client):
        resp = client.post("/submit", data={"body": _short_body()})
        assert resp.status_code == 400
        assert b"at least" in resp.data

    def test_missing_body(self, client):
        resp = client.post("/submit", data={})
        assert resp.status_code == 400

    def test_with_pen_name(self, client):
        resp = client.post("/submit", data={"body": _dispatch_body(), "pen_name": "Anon"})
        assert resp.status_code == 200
        assert b"dispatch has joined the pool" in resp.data


class TestPostSubmitJSON:
    def test_valid_dispatch_json(self, client):
        resp = client.post("/submit", json={"body": _dispatch_body()})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"
        assert data["kind"] == "dispatch"

    def test_valid_feature_json(self, client):
        resp = client.post("/submit", json={"body": _feature_body()})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"
        assert data["kind"] == "feature"

    def test_too_short_json(self, client):
        resp = client.post("/submit", json={"body": _short_body()})
        assert resp.status_code == 400
        data = resp.get_json()
        assert data["status"] == "error"

    def test_missing_body_json(self, client):
        resp = client.post("/submit", json={})
        assert resp.status_code == 400

    def test_with_pen_name_json(self, client):
        resp = client.post("/submit", json={"body": _dispatch_body(), "pen_name": "Scribe"})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"
