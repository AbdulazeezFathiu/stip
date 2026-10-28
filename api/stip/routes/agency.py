"""The agency's draft reviewer (the seller's `reviewer` role): a server-to-server API on the review queue.

Auth: "Authorization: Bearer <STIP_AGENCY_TOKEN>". Unset token = the API is off (404). The agency never sees
appraiser text: the reading is done here, by the review check (stip/ai/review.py), a model call on Stip's own
Anthropic key under the API's commercial terms. The agency orchestrates: it asks for the check, then applies the
verdict or escalates, and logs why.

    GET  /stip/agency/review/queue          drafts waiting (review or blocked), not yet escalated, with any verdict
    GET  /stip/agency/review/{ref}          one draft's metadata: due, counts, guard rules, the check's verdict
    POST /stip/agency/review/{ref}/check    run the review check (one model call): verdict, checks, reasons,
                                            which fields an edit replaces
    POST /stip/agency/review/{ref}/decision {"decision": "approve" | "edit" | "escalate", "summary": "...",
                                             "checks": {...}}

approve sends the draft when the check said approve; edit sends the check's edited draft (the value guard runs
again) when the check said edit; both need a check of the draft as it is now. escalate leaves it for Subomi in
/admin, at any time. Every decision is an Event (the /admin activity feed and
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
from ..ai.client import DraftError
from ..ai.review import ReviewRefused, draft_hash, public_view, revisions_used, run_check, run_revise
from ..pipeline import PipelineError, approve, save_edit
from ..timeutil import fmt_ct
from ..views import due_info

router = APIRouter(prefix="/stip/agency", tags=["agency"])

WAITING = ("review", "blocked")
DECISION_KINDS = ("review.approved", "review.edited", "review.escalated", "review.closed")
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
    """Drafts held for a person: an unresolved review.escalated event (reopen resolves it and hands the draft back)."""
    return {rid for (rid,) in db.query(Event.request_id).filter(Event.kind == "review.escalated",
                                                                  Event.resolved.is_(False),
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
        "check": _current_check(r),
    }


def _current_check(r: RevisionRequest) -> dict | None:
    """The stored verdict, only if it judged the draft as it is now."""
    c = r.review_check
    if not c or c.get("draft_hash") != draft_hash(r.current_draft):
        return None
    return public_view(c)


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


@router.get("/review/escalations", dependencies=[Depends(agency_auth)])
def escalations(db: Session = Depends(get_db)):
    """Drafts held for a person (agency or fallback escalations) still waiting: event id, ref, source, due. No text.
    The seller mirrors the fallback ones into its escalations, for Wren's daily brief."""
    rows = (db.query(Event, RevisionRequest).join(RevisionRequest, Event.request_id == RevisionRequest.id)
            .filter(Event.kind == "review.escalated", Event.resolved.is_(False), RevisionRequest.status.in_(WAITING))
            .order_by(Event.id).all())
    return {"items": [{"event_id": e.id, "ref": r.ref, "source": "fallback" if e.detail.startswith("fallback:") else "agency",
                       "kind": ((r.review_check or {}).get("escalate_kind") or "check_unavailable"),
                       "due_ct": fmt_ct(r.due_at), "escalated_at": e.created_at.isoformat()} for e, r in rows]}


@router.get("/review/{ref}", dependencies=[Depends(agency_auth)])
def detail(ref: str, db: Session = Depends(get_db)):
    req = _get(db, ref)
    guard = req.guard or {}
    return {
        **_summary(req, utcnow()),
        "escalated": req.id in _escalated_ids(db),
        "form": req.form_type, "source": req.source,
        "redaction_counts": req.redaction_counts, "warnings": req.warnings,
        "guard": {"blocked": bool(guard.get("blocked")), "rules": [f.get("rule") for f in guard.get("findings") or []]},
        "edited": req.draft_edited is not None,
        "revisions_used": revisions_used(db, req),
        "revisions_left": max(0, get_settings().review_revisions_per_request - revisions_used(db, req)),
    }


@router.post("/review/{ref}/check", dependencies=[Depends(agency_auth)])
def check(ref: str, db: Session = Depends(get_db)):
    req = _get(db, ref)
    if req.id in _escalated_ids(db):
        raise HTTPException(409, "already_escalated")
    try:
        c = run_check(db, req)
    except ReviewRefused as e:
        raise HTTPException(e.status, e.code) from e
    except DraftError as e:
        db.commit()  # keep the AiCall row: a failed call still counts
        raise HTTPException(502, f"review_failed:{e.kind}") from e
    db.commit()
    return {"ok": True, "ref": req.ref, **public_view(c)}


class DecisionIn(BaseModel):
    decision: str
    summary: str = Field("", max_length=2000)  # what was checked and why; stored in the audit trail
    checks: dict = Field(default_factory=dict)  # optional; the check's own findings are logged with the decision


@router.post("/review/{ref}/decision", dependencies=[Depends(agency_auth)])
def decide(ref: str, body: DecisionIn, db: Session = Depends(get_db)):
    s = get_settings()
    req = _get(db, ref)
    if body.decision not in ("approve", "edit", "escalate", "close"):
        raise HTTPException(422, "decision must be approve, edit, escalate or close")
    if not body.summary.strip():
        raise HTTPException(422, "summary_required")
    if decisions_today(db) >= s.agency_review_daily_cap:
        raise HTTPException(429, "daily_review_cap")
    if req.id in _escalated_ids(db):
        raise HTTPException(409, "already_escalated")
    if req.status not in WAITING:
        raise HTTPException(409, "not_in_review")
    current = req.review_check if (req.review_check or {}).get("draft_hash") == draft_hash(req.current_draft) else None
    found = (current or {}).get("checks") or body.checks
    checks = ", ".join(f"{k}={'yes' if v is True else 'no' if v is False else v}" for k, v in found.items())
    if current:
        checks = f"check={current['verdict']}" + (f", {checks}" if checks else "")
    note = f"{body.summary.strip()} [{checks}]" if checks else body.summary.strip()
    if body.decision in ("approve", "edit"):
        if not current:
            raise HTTPException(409, "check_first")
        if current["verdict"] != body.decision:
            raise HTTPException(409, f"check_said_{current['verdict']}")

    kind = (current or {}).get("escalate_kind") or ""
    if body.decision == "close":
        if kind != "not_a_request":
            raise HTTPException(409, "close_needs_not_a_request_check")
        from ..review_policy import close_not_a_request
        close_not_a_request(db, req, "agency")
        db.commit()
        log("review.agency", ref=req.ref, decision="close")
        return {"ok": True, "ref": req.ref, "status": req.status, "decision": "close"}

    if body.decision == "escalate":
        # A person is only for what a fresh draft can't fix. Ordinary failures go back to the reviser first.
        from ..review_policy import can_revise, hold
        if kind == "fixable" and can_revise(db, req):
            raise HTTPException(409, "revise_first")
        if kind == "not_a_request":
            raise HTTPException(409, "close_instead")
        hold(db, req, f"agency reviewer escalated: {note}", "agency")
        db.commit()
        log("review.agency", ref=req.ref, decision="escalate")
        return {"ok": True, "ref": req.ref, "status": req.status, "decision": "escalate"}

    reviewer = reviewer_user(db)
    if body.decision == "edit":
        try:
            save_edit(db, req, current["edited_draft"])
        except PipelineError as e:
            db.rollback()
            raise HTTPException(e.status, e.code) from e
        if req.status == "blocked":
            accounts.event(db, "review.edit_blocked", f"{req.ref}: reviewer's edit still fails the value guard",
                           level="alert", account_id=req.account_id, request_id=req.id)
            db.commit()
            return {"ok": False, "refused": "blocked_by_value_guard", "ref": req.ref,
                    "guard_rules": [f.get("rule") for f in (req.guard or {}).get("findings") or []],
                    "next_step": "escalate"}
    try:
        approve(db, req, reviewer)
    except PipelineError as e:
        db.commit()  # keep a status change to "blocked"
        return {"ok": False, "refused": e.code, "ref": req.ref,
                "guard_rules": [f.get("rule") for f in (req.guard or {}).get("findings") or []],
                "next_step": "run the check again if the draft changed, or escalate"}
    kind = "review.edited" if body.decision == "edit" else "review.approved"
    accounts.event(db, kind, f"{req.ref}: agency reviewer {'edited and ' if body.decision == 'edit' else ''}approved: {note}",
                   account_id=req.account_id, request_id=req.id)
    db.commit()
    log("review.agency", ref=req.ref, decision=body.decision, items=req.item_count, flags=req.flag_count)
    return {"ok": True, "ref": req.ref, "status": req.status, "decision": body.decision, "sent_ct": fmt_ct(req.sent_at)}


@router.post("/review/{ref}/revise", dependencies=[Depends(agency_auth)])
def revise(ref: str, db: Session = Depends(get_db)):
    """A fresh draft on Stip's own key from the request, the notes and the last check's findings (only after a check
    whose failures are fixable, or a value-guard block). The new draft needs a new check before any decision."""
    req = _get(db, ref)
    if req.id in _escalated_ids(db):
        raise HTTPException(409, "already_escalated")
    try:
        run_revise(db, req)
    except ReviewRefused as e:
        db.commit()
        raise HTTPException(e.status, e.code) from e
    except DraftError as e:
        db.commit()
        raise HTTPException(502, f"revise_failed:{e.kind}") from e
    accounts.event(db, "review.revised", f"agency: {req.ref} redrafted after the check's findings "
                   f"(revision {revisions_used(db, req)})", account_id=req.account_id, request_id=req.id)
    db.commit()
    return {"ok": True, "ref": req.ref, "status": req.status, "revisions_used": revisions_used(db, req),
            "guard_blocked": req.status == "blocked", "next_step": "check"}


@router.post("/review/{ref}/resolve", dependencies=[Depends(agency_auth)])
def resolve_one(ref: str, db: Session = Depends(get_db)):
    """Run the whole policy now (stip/review_policy.py): check, revise and re-check as needed, then send, close or
    hold. Returns what happened (approved, edited, closed, held) and the final check's booleans."""
    from ..review_policy import resolve
    s = get_settings()
    req = _get(db, ref)
    if decisions_today(db) >= s.agency_review_daily_cap:
        raise HTTPException(429, "daily_review_cap")
    if req.id in _escalated_ids(db):
        raise HTTPException(409, "already_escalated")
    if req.status not in WAITING:
        raise HTTPException(409, "not_in_review")
    what = resolve(db, req, utcnow(), "agency")
    db.commit()
    log("review.agency", ref=req.ref, decision="resolve", outcome=what)
    return {"ok": what != "held", "ref": req.ref, "outcome": what, "status": req.status,
            "revisions_used": revisions_used(db, req), "check": _current_check(req) or public_view(req.review_check)}


class ReopenIn(BaseModel):
    summary: str = Field(..., min_length=1, max_length=2000)


@router.post("/review/{ref}/reopen", dependencies=[Depends(agency_auth)])
def reopen(ref: str, body: ReopenIn, db: Session = Depends(get_db)):
    """Hand an escalated draft back to the review queue (its escalation events are resolved, with a note)."""
    req = _get(db, ref)
    if req.status not in WAITING:
        raise HTTPException(409, "not_in_review")
    evs = db.query(Event).filter(Event.kind == "review.escalated", Event.request_id == req.id,
                                 Event.resolved.is_(False)).all()
    if not evs:
        raise HTTPException(409, "not_escalated")
    for e in evs:
        e.resolved = True
    accounts.event(db, "review.reopened", f"agency: {req.ref} handed back to review: {body.summary.strip()}",
                   account_id=req.account_id, request_id=req.id)
    db.commit()
    return {"ok": True, "ref": req.ref, "reopened": len(evs)}
