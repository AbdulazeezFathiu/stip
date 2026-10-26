"""Daily counts for the agency (the seller saves them as a `usage` report, once a day). Counts only: no refs, names,
emails, addresses or request text ever leave this endpoint.

Auth: the agency token, as for /stip/agency/review (unset token = 404).

    GET /stip/agency/stats/daily?day=YYYY-MM-DD   one UTC day (default: yesterday), plus totals and the queue now
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Account, AiCall, Event, RevisionRequest, User, utcnow
from .agency import REVIEWER_EMAIL, WAITING, agency_auth

router = APIRouter(prefix="/stip/agency/stats", tags=["agency"])


def _counts(db: Session, start: datetime | None, end: datetime | None) -> dict:
    """Counts for [start, end); None on both = since launch."""
    def window(q, col):  # noqa: ANN001, ANN202
        if start is not None:
            q = q.filter(col >= start, col < end)
        return q

    req = window(db.query(RevisionRequest), RevisionRequest.received_at)
    received = req.count()
    free = req.filter(RevisionRequest.is_free.is_(True)).count()
    generated = window(db.query(func.count(func.distinct(AiCall.request_id)))
                       .filter(AiCall.ok.is_(True), AiCall.request_id.isnot(None),
                               ~AiCall.prompt_version.like("review-%")), AiCall.created_at).scalar() or 0
    sent = window(db.query(RevisionRequest).filter(RevisionRequest.sent_at.isnot(None)), RevisionRequest.sent_at)
    delivered = sent.count()
    delivered_free = sent.filter(RevisionRequest.is_free.is_(True)).count()
    reviewer = db.query(User.id).filter(User.email == REVIEWER_EMAIL).scalar()
    by_agency = sent.filter(RevisionRequest.approved_by == reviewer).count() if reviewer else 0
    joined = window(db.query(Event).filter(Event.kind == "billing.member"), Event.created_at).count()
    return {
        "requests_received": received,
        "free_draft_requests": free,
        "drafts_generated": int(generated),
        "drafts_delivered": delivered,
        "drafts_delivered_free": delivered_free,
        "delivered_after_agency_review": by_agency,
        "delivered_after_admin_review": delivered - by_agency,
        "members_joined": joined,
    }


@router.get("/daily", dependencies=[Depends(agency_auth)])
def daily(day: str | None = None, db: Session = Depends(get_db)):
    now = utcnow()
    if day:
        try:
            d = date.fromisoformat(day)
        except ValueError:
            raise HTTPException(422, "day must be YYYY-MM-DD") from None
    else:
        d = now.astimezone(timezone.utc).date() - timedelta(days=1)
    start = datetime.combine(d, time(0), tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    members_now = sum(1 for a in db.query(Account).filter(Account.plan_status.in_(("active", "trialing", "canceled")))
                      if a.is_member(now))
    return {
        "day": d.isoformat(),
        "window": "UTC day",
        "day_counts": _counts(db, start, end),
        "since_launch": _counts(db, None, None),
        "now": {
            "drafts_waiting_review": db.query(RevisionRequest).filter(RevisionRequest.status.in_(WAITING)).count(),
            "members_active": members_now,
        },
    }
