import datetime
import random

from herald.db import db
from herald.models.submission import Submission


def draw_submissions(issue_id: int) -> tuple[list[Submission], Submission | None]:
    """Draw submissions for an issue using age-weighted random selection.

    Returns (dispatches, feature) where dispatches is a list of 3 or empty,
    and feature is a single Submission or None.  Marks drawn submissions with
    *used_in_issue_id* but does NOT commit — the caller owns the transaction.
    """
    now = datetime.datetime.utcnow()

    # --- dispatches -----------------------------------------------------------
    candidates = Submission.query.filter_by(kind="dispatch", used_in_issue_id=None).all()

    if len(candidates) < 3:
        dispatches: list[Submission] = []
    else:
        dispatches = _weighted_draw(candidates, 3, now)

    # --- feature --------------------------------------------------------------
    feature_candidates = Submission.query.filter_by(kind="feature", used_in_issue_id=None).all()

    if feature_candidates:
        feature: Submission | None = _weighted_draw(feature_candidates, 1, now)[0]
    else:
        feature = None

    # --- mark drawn submissions -----------------------------------------------
    for sub in dispatches:
        sub.used_in_issue_id = issue_id
    if feature is not None:
        feature.used_in_issue_id = issue_id

    return dispatches, feature


def _weighted_draw(
    candidates: list[Submission], k: int, now: datetime.datetime
) -> list[Submission]:
    """Pick *k* submissions via weighted random selection without replacement."""
    pool = list(candidates)
    drawn: list[Submission] = []
    for _ in range(k):
        weights = [max((now - c.created_at).days, 0) + 1 for c in pool]
        chosen = random.choices(pool, weights=weights, k=1)[0]
        drawn.append(chosen)
        pool.remove(chosen)
    return drawn
