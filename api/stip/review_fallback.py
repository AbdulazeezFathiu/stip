"""The hands-off fallback: if no review decision has been made STIP_REVIEW_FALLBACK_MINUTES (75) before a draft's due
time, Stip runs the whole review policy itself (stip/review_policy.py), so nothing depends on the agency being awake:
check, then send an approve or edit verdict (the value guard runs again), send ordinary failures back for a fresh
draft and check again, close inputs that aren't revision requests, and hold only unsafe drafts or ones still
failing after the allowed revisions (the appraiser gets the "delayed" email once, and the hold reaches Subomi in
Wren's daily brief via GET /stip/agency/review/escalations).

Same caps as the agency (stip/ai/review.py). Every action is an Event whose detail starts "fallback:". Runs from
the in-process scheduler every minute; STIP_REVIEW_FALLBACK_MINUTES=0 turns it off.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .config import get_settings
from .models import RevisionRequest, utcnow
from .review_policy import hold, resolve
from .routes.agency import waiting


def _hold(db: Session, req: RevisionRequest, why: str) -> None:  # kept for callers of the old name
    hold(db, req, why, "fallback")


def act(db: Session, req: RevisionRequest, now: datetime | None = None) -> str:
    """One draft. Returns what happened: approved, edited, closed, held."""
    return resolve(db, req, now or utcnow(), "fallback")


def run(db: Session, now: datetime | None = None) -> dict:
    s = get_settings()
    now = now or utcnow()
    out = {"approved": 0, "edited": 0, "held": 0}
    if s.review_fallback_minutes <= 0:
        return out
    horizon = now + timedelta(minutes=s.review_fallback_minutes)
    for req in waiting(db):
        if req.due_at > horizon:
            continue
        what = act(db, req, now)
        out[what] = out.get(what, 0) + 1
        db.commit()
    return out
