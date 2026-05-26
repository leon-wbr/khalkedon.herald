import datetime

from herald.db import db


class Newsletter(db.Model):
    __tablename__ = "newsletters"

    id: int = db.Column(db.Integer, primary_key=True)
    date: datetime.date = db.Column(db.Date, nullable=False, unique=True, index=True)
    edition_no: int = db.Column(db.Integer, nullable=False)
    headline: str = db.Column(db.Text, nullable=False)
    body: str = db.Column(db.Text, nullable=False, default="")
    created_at: datetime.datetime = db.Column(
        db.DateTime, nullable=False, default=datetime.datetime.utcnow
    )

    def __repr__(self) -> str:
        return f"<Newsletter #{self.edition_no} {self.date}>"
