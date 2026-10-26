"""The agency's draft reviewer (the seller's `reviewer` role): a server-to-server API on the review queue.

Auth: "Authorization: Bearer <STIP_AGENCY_TOKEN>". Unset token = the API is off (404). The reviewer sees only the
redacted request, notes and draft (identifiers are [subject], [loan], ...): no names, addresses or emails.

    GET  /stip/agency/review/queue          drafts waiting (review or blocked), not yet escalated
    GET  /stip/agency/review/{ref}          one draft with the redacted request, notes, guard and warnings
    POST /stip/agency/review/{ref}/decision {"decision": "approve" | "edit" | "escalate", "summary": "...",
                                             "checks": {...}, "draft": {...} (edit only)}

approve sends the current draft; edit saves the reviewer's version (the value guard runs again) and sends it if the
guard passes; escalate leaves it for Subomi in /admin. Every decision is an Event (the /admin activity feed and
the audit trail) and counts toward STIP_AGENCY_REVIEW_DAILY_CAP (UTC day); at the cap the queue reads empty and
decisions are refused, so the reviewer stops.
"""

from __future__ import annotations

import hmac
from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import accounts
from ..config import get_settings
from ..db import get_db
from ..log import log
from ..models import Account, Event, RevisionRequest, User, utcnow
from ..pipeline import PipelineError, approve, save_edit
from ..timeutil import fmt_ct
from ..views import due_info

router = APIRouter(prefix="/stip/agency", tags=["agency"])

WAITING = ("review", "blocked")
DECISION_KINDS = ("review.approved", "review.edited", "review.escalated")
REVIEWER_EMAIL = "reviewer@agency.invalid"  # the system user approvals are recorded under; can never sign in


def agency_auth(request: Request) -> None:
    token = get_settings().agency_token
    if not token:
        raise HTTPException(404, "not_found")
    got = request.headers.get("authorization", "")
    if not got.startswith("Bearer ") or not hmac.compare_digest(got[7:].strip(), token):
        raise HTTPException(401, "bad_token")


def reviewer_user(db: Session) -> User:
    user = accounts.find_user(db, REVIEWER_EMAIL)
    if user:
        return user
    account = Account(name="agency", inbound_localpart=accounts._localpart(db, "agency-reviewer"))
    db.add(account)
    db.flush()
    user = User(account_id=account.id, email=REVIEWER_EMAIL, first_name="Agency reviewer", role="reviewer")
    db.add(user)
    db.flush()
    return user


def _escalated_ids(db: Session) -> set[int]:
    return {rid for (rid,) in db.query(Event.request_id).filter(Event.kind == "review.escalated",
                                                                  Event.request_id.isnot(None)).all()}


def decisions_today(db: Session, now: datetime | None = None) -> int:
    now = now or utcnow()
    start = datetime.combine(now.astimezone(timezone.utc).date(), time(0), tzinfo=timezone.utc)
    return db.query(Event).filter(Event.kind.in_(DECISION_KINDS), Event.created_at >= start).count()


def waiting(db: Session) -> list[RevisionRequest]:
    """Drafts the reviewer should look at: in review or blocked, and not escalated."""
    esc = _escalated_ids(db)
    rows = (db.query(RevisionRequest).filter(RevisionRequest.status.in_(WAITING))
            .order_by(RevisionRequest.due_at.asc(), RevisionRequest.received_at.asc()).all())
    return [r for r in rows if r.id not in esc]


def pending_counter(db: Session) -> tuple[int, int]:
    """For the agency's wake: (drafts waiting, newest id), or (0, 0) at the daily cap."""
    if decisions_today(db) >= get_settings().agency_review_daily_cap:
        return 0, 0
    rows = waiting(db)
    return len(rows), max((r.id for r in rows), default=0)


def _summary(r: RevisionRequest, now: datetime) -> dict:
    due = due_info(r, now)
    return {
        "id": r.id, "ref": r.ref, "status": r.status, "same_day": r.same_day, "is_free": r.is_free,
        "received_ct": fmt_ct(r.received_at), "due_ct": fmt_ct(r.due_at), "due_at": r.due_at.isoformat(),
        "minutes_to_due": int((r.due_at - now).total_seconds() // 60), "due_state": due.get("state"),
        "items": r.item_count, "flags": r.flag_count, "guard_blocked": r.status == "blocked",
    }


@router.get("/review/queue", dependencies=[Depends(agency_auth)])
def queue(db: Session = Depends(get_db)):
    s = get_settings()
    now = utcnow()
    used = decisions_today(db, now)
    capped = used >= s.agency_review_daily_cap
    rows = [] if capped else waiting(db)
    return {"now_ct": fmt_ct(now), "decisions_today": used, "daily_cap": s.agency_review_daily_cap, "capped": capped,
            "items": [_summary(r, now) for r in rows]}


def _get(db: Session, ref: str) -> RevisionRequest:
    req = db.query(RevisionRequest).filter(RevisionRequest.ref == ref).first()
    if not req:
        raise HTTPException(404, "not_found")
    return req


@router.get("/review/{ref}", dependencies=[Depends(agency_auth)])
def detail(ref: str, db: Session = Depends(get_db)):
    req = _get(db, ref)
    return {
        **_summary(req, utcnow()),
        "escalated": req.id in _escalated_ids(db),
        "form": req.form_type, "client_due": req.client_due, "source": req.source,
        "request_redacted": req.request_text, "notes_redacted": req.notes_text,
        "redaction_counts": req.redaction_counts, "warnings": req.warnings,
        "guard": req.guard, "draft": req.current_draft, "draft_original": req.draft,
        "edited": req.draft_edited is not None,
    }


class DecisionIn(BaseModel):
    decision: str
    summary: str = Field("", max_length=2000)  # what was checked and why; stored in the audit trail
    checks: dict = Field(default_factory=dict)  # e.g. {"matches_notes": true, "no_value_change": true, ...}
    draft: dict | None = None


@router.post("/review/{ref}/decision", dependencies=[Depends(agency_auth)])
def decide(ref: str, body: DecisionIn, db: Session = Depends(get_db)):
    s = get_settings()
    req = _get(db, ref)
    if body.decision not in ("approve", "edit", "escalate"):
        raise HTTPException(422, "decision must be approve, edit or escalate")
    if not body.summary.strip():
        raise HTTPException(422, "summary_required")
    if decisions_today(db) >= s.agency_review_daily_cap:
        raise HTTPException(429, "daily_review_cap")
    if req.id in _escalated_ids(db):
        raise HTTPException(409, "already_escalated")
    if req.status not in WAITING:
        raise HTTPException(409, "not_in_review")
    checks = ", ".join(f"{k}={'yes' if v is True else 'no' if v is False else v}" for k, v in body.checks.items())
    note = f"{body.summary.strip()} [{checks}]" if checks else body.summary.strip()

    if body.decision == "escalate":
        accounts.event(db, "review.escalated", f"{req.ref}: agency reviewer escalated: {note}", level="alert",
                       account_id=req.account_id, request_id=req.id)
        db.commit()
        log("review.agency", ref=req.ref, decision="escalate")
        return {"ok": True, "ref": req.ref, "status": req.status, "decision": "escalate"}

    reviewer = reviewer_user(db)
    if body.decision == "edit":
        if not body.draft:
            raise HTTPException(422, "draft_required")
        try:
            save_edit(db, req, body.draft)
        except PipelineError as e:
            db.rollback()
            raise HTTPException(e.status, e.code) from e
        if req.status == "blocked":
            accounts.event(db, "review.edit_blocked", f"{req.ref}: reviewer's edit still fails the value guard",
                           level="alert", account_id=req.account_id, request_id=req.id)
            db.commit()
            return {"ok": False, "refused": "blocked_by_value_guard", "ref": req.ref, "guard": req.guard,
                    "next_step": "fix the findings and edit again, or escalate"}
    try:
        approve(db, req, reviewer)
    except PipelineError as e:
        db.commit()  # keep a status change to "blocked"
        return {"ok": False, "refused": e.code, "ref": req.ref, "guard": req.guard,
                "next_step": "edit the draft to clear the guard findings, or escalate"}
    kind = "review.edited" if body.decision == "edit" else "review.approved"
    accounts.event(db, kind, f"{req.ref}: agency reviewer {'edited and ' if body.decision == 'edit' else ''}approved: {note}",
                   account_id=req.account_id, request_id=req.id)
    db.commit()
    log("review.agency", ref=req.ref, decision=body.decision, items=req.item_count, flags=req.flag_count)
    return {"ok": True, "ref": req.ref, "status": req.status, "decision": body.decision, "sent_ct": fmt_ct(req.sent_at)}
