import datetime

from herald.db import db

DISPATCH_MIN_CHARS = 20
DISPATCH_MAX_CHARS = 300


class Submission(db.Model):
    __tablename__ = "submissions"

    id: int = db.Column(db.Integer, primary_key=True)
    body: str = db.Column(db.Text, nullable=False)
    pen_name: str | None = db.Column(db.Text, nullable=True)
    kind: str = db.Column(db.String(16), nullable=False)
    used_in_issue_id: int | None = db.Column(
        db.Integer, db.ForeignKey("newsletters.id"), nullable=True, index=True
    )
    created_at: datetime.datetime = db.Column(
        db.DateTime, nullable=False, default=datetime.datetime.utcnow
    )

    def __repr__(self) -> str:
        return f"<Submission #{self.id} kind={self.kind!r}>"
