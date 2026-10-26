"""The hands-off fallback: if no review decision has been made STIP_REVIEW_FALLBACK_MINUTES (75) before a draft's due
time, Stip checks the draft itself and acts on the verdict, so nothing depends on the agency being awake.

- approve or edit: applied exactly as the agency's decision would be (the edit is the check's own, and the value
  guard runs again before anything is sent).
- escalate (or a check that can't run, or an edit the guard refuses): the draft is held for /admin, the appraiser
  gets the "delayed" email once, and the escalation reaches Subomi in Wren's daily brief (the seller mirrors it from
  GET /stip/agency/review/escalations).

Same review cap and 2-checks-per-draft limit as the agency (stip/ai/review.py); a stored check of the current draft
is reused, not repeated. Every action is an Event whose detail starts "fallback:" (the audit trail). Runs from the
in-process scheduler every minute; STIP_REVIEW_FALLBACK_MINUTES=0 turns it off.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from . import accounts
from .ai.client import DraftError
from .ai.review import ReviewRefused, draft_hash, run_check
from .config import get_settings
from .log import log
from .mailer import notice
from .models import RevisionRequest, utcnow
from .pipeline import PipelineError, approve, save_edit
from .routes.agency import reviewer_user, waiting
from .timeutil import fmt_ct


def _hold(db: Session, req: RevisionRequest, why: str) -> None:
    accounts.event(db, "review.escalated", f"fallback: {req.ref} held for review ({why})", level="alert",
                   account_id=req.account_id, request_id=req.id)
    if not req.delay_notice_sent:
        notice(
            db, to=req.deliver_to, kind="delayed", subject=f"{req.ref} is delayed",
            title="Your draft is delayed",
            preheader=f"{req.ref} needs one more check before we send it. Nothing is lost.",
            paragraphs=[
                f"Your draft for {req.ref} needs one more check before we send it. Nothing is lost.",
                f"It may reach you after {fmt_ct(req.due_at)}. We'll send it as soon as it's ready.",
                "If your client's deadline is tight, reply to this email and say so.",
            ],
            facts=[("Request", req.ref), ("Was due", fmt_ct(req.due_at))],
            account=req.account, request=req,
        )
        req.delay_notice_sent = True
    db.flush()
    log("review.fallback", ref=req.ref, action="hold", why=why)


def act(db: Session, req: RevisionRequest, now: datetime | None = None) -> str:
    """One draft. Returns what happened: approved, edited, held."""
    now = now or utcnow()
    check = req.review_check if (req.review_check or {}).get("draft_hash") == draft_hash(req.current_draft) else None
    if check is None:
        try:
            check = run_check(db, req, now)
        except (ReviewRefused, DraftError) as e:
            _hold(db, req, f"check unavailable: {getattr(e, 'code', None) or getattr(e, 'kind', 'error')}")
            return "held"
    verdict = check["verdict"]
    failed = [k for k, v in check["checks"].items() if not v]
    if verdict == "escalate" or (verdict == "approve" and failed) or not check["checks"].get("redaction_ok", True):
        _hold(db, req, f"check said {verdict}" + (f"; failed {', '.join(failed)}" if failed else ""))
        return "held"
    reviewer = reviewer_user(db)
    if verdict == "edit":
        try:
            save_edit(db, req, check["edited_draft"])
        except PipelineError as e:
            _hold(db, req, f"edit not saved: {e.code}")
            return "held"
        if req.status == "blocked":
            _hold(db, req, "the edit failed the value guard")
            return "held"
    try:
        approve(db, req, reviewer, now)
    except PipelineError as e:
        _hold(db, req, f"not sent: {e.code}")
        return "held"
    kind = "review.edited" if verdict == "edit" else "review.approved"
    accounts.event(db, kind, f"fallback: {req.ref} {'edited and ' if verdict == 'edit' else ''}approved by Stip's own "
                   f"check (due {fmt_ct(req.due_at)}; no agency decision by then)", account_id=req.account_id,
                   request_id=req.id)
    log("review.fallback", ref=req.ref, action="edited" if verdict == "edit" else "approved")
    return "edited" if verdict == "edit" else "approved"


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
        out[act(db, req, now)] += 1
        db.commit()
    return out
