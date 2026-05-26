import datetime

import pytest

from herald import create_app
from herald.db import db as _db
from herald.draw import draw_submissions
from herald.models.submission import Submission


@pytest.fixture
def app():
    app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "TESTING": True})
    with app.app_context():
        _db.create_all()
        yield app


@pytest.fixture
def db_session(app):
    with app.app_context():
        yield _db.session
        _db.session.rollback()


def _make_submission(session, kind="dispatch", days_ago=0, used_in_issue_id=None):
    sub = Submission(
        body="Some body text for testing",
        kind=kind,
        created_at=datetime.datetime.utcnow() - datetime.timedelta(days=days_ago),
        used_in_issue_id=used_in_issue_id,
    )
    session.add(sub)
    session.flush()
    return sub


class TestDrawDispatches:
    def test_fewer_than_three_returns_empty(self, db_session):
        _make_submission(db_session, kind="dispatch")
        _make_submission(db_session, kind="dispatch")
        dispatches, _ = draw_submissions(issue_id=1)
        assert dispatches == []

    def test_exactly_three_returns_three(self, db_session):
        for i in range(3):
            _make_submission(db_session, kind="dispatch", days_ago=i)
        dispatches, _ = draw_submissions(issue_id=1)
        assert len(dispatches) == 3

    def test_more_than_three_returns_three(self, db_session):
        for i in range(10):
            _make_submission(db_session, kind="dispatch", days_ago=i)
        dispatches, _ = draw_submissions(issue_id=1)
        assert len(dispatches) == 3


class TestDrawFeature:
    def test_returns_feature_when_exists(self, db_session):
        _make_submission(db_session, kind="feature")
        _, feature = draw_submissions(issue_id=1)
        assert feature is not None
        assert feature.kind == "feature"

    def test_returns_none_when_no_features(self, db_session):
        for i in range(3):
            _make_submission(db_session, kind="dispatch", days_ago=i)
        _, feature = draw_submissions(issue_id=1)
        assert feature is None


class TestDrawMarking:
    def test_drawn_submissions_marked_with_issue_id(self, db_session):
        for i in range(3):
            _make_submission(db_session, kind="dispatch", days_ago=i)
        _make_submission(db_session, kind="feature")

        dispatches, feature = draw_submissions(issue_id=42)

        for d in dispatches:
            assert d.used_in_issue_id == 42
        assert feature.used_in_issue_id == 42

    def test_already_used_submissions_not_drawn(self, db_session):
        # Create 2 already-used dispatches and 3 unused ones
        _make_submission(db_session, kind="dispatch", days_ago=1, used_in_issue_id=99)
        _make_submission(db_session, kind="dispatch", days_ago=2, used_in_issue_id=99)
        unused = []
        for i in range(3):
            unused.append(_make_submission(db_session, kind="dispatch", days_ago=i))

        dispatches, _ = draw_submissions(issue_id=1)

        assert len(dispatches) == 3
        drawn_ids = {d.id for d in dispatches}
        unused_ids = {s.id for s in unused}
        assert drawn_ids == unused_ids
