"""Who handles a draft the review check didn't pass. Shared by the agency's API (stip/routes/agency.py) and the
hands-off fallback (stip/review_fallback.py), so both follow one policy:

- approve, or edit that passes the value guard: sent.
- fixable (items missed or misnumbered, wording, answers that should be flags, invented facts, a guard block): back
  to the reviser. One fresh draft on Stip's own key with the check's reasons (stip/ai/review.run_revise), then a
  new check. At most STIP_REVIEW_REVISIONS_PER_REQUEST times.
- not_a_request (a pitch, a question about the service, an empty message): closed with one short note asking them
  to reply with the request if they meant to send one. Their free draft stays unused. No person needed.
- unsafe (a redaction failure, a legal threat, value pressure flags can't contain) or fixes used up: held for a
  person. The appraiser gets the "delayed" email once, and the hold reaches Subomi in Wren's daily brief.

Every action is an Event; the detail starts with the caller's prefix ("fallback:" or "agency:")."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from . import accounts
from .ai.client import DraftError
from .ai.review import ReviewRefused, draft_hash, kind_of, revisions_used, run_check, run_revise
from .config import get_settings
from .log import log
from .mailer import notice
from .models import RevisionRequest, utcnow
from .pipeline import PipelineError, approve, reject, save_edit
from .timeutil import fmt_ct

NOT_A_REQUEST_NOTE = (
    "We couldn't find an appraisal revision request in your email, so there is no draft to send.\n\n"
    "If you meant to send one, reply to this email with the reviewer's request and your notes, and we'll draft "
    "the reply. Your free draft hasn't been used."
)


def current_check(req: RevisionRequest) -> dict | None:
    c = req.review_check
    if not c or "escalate_kind" not in c:  # stored before review-v2: check again so the model classifies it
        return None
    return c if c.get("draft_hash") == draft_hash(req.current_draft) else None


def hold(db: Session, req: RevisionRequest, why: str, prefix: str = "fallback") -> None:
    """Leave it for a person: one escalation event, and the delayed email to the appraiser once."""
    accounts.event(db, "review.escalated", f"{prefix}: {req.ref} held for review ({why})", level="alert",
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
    log("review.hold", ref=req.ref, source=prefix, why=why)


def close_not_a_request(db: Session, req: RevisionRequest, prefix: str = "fallback") -> None:
    from .routes.agency import reviewer_user

    note = NOT_A_REQUEST_NOTE
    if utcnow() > req.due_at:
        note = "Sorry for the slow reply.\n\n" + note
    reject(db, req, reviewer_user(db), note)
    accounts.event(db, "review.closed", f"{prefix}: {req.ref} closed: not a revision request (no draft sent; "
                   f"the sender was asked to reply with a request)", account_id=req.account_id, request_id=req.id)
    log("review.closed", ref=req.ref, source=prefix)


def can_revise(db: Session, req: RevisionRequest) -> bool:
    return revisions_used(db, req) < get_settings().review_revisions_per_request


def resolve(db: Session, req: RevisionRequest, now: datetime | None = None, prefix: str = "fallback") -> str:
    """Run the whole policy on one draft: check, revise and re-check as needed, then send, close or hold.
    Returns approved, edited, closed or held."""
    from .routes.agency import reviewer_user

    now = now or utcnow()
    for _ in range(get_settings().review_revisions_per_request + 2):
        check = current_check(req)
        if check is None:
            try:
                check = run_check(db, req, now)
            except (ReviewRefused, DraftError) as e:
                hold(db, req, f"check unavailable: {getattr(e, 'code', None) or getattr(e, 'kind', 'error')}", prefix)
                return "held"
        verdict, kind = check["verdict"], kind_of(check)
        if kind == "unsafe":
            hold(db, req, "unsafe: " + ", ".join(k for k, v in check["checks"].items() if not v) or "unsafe", prefix)
            return "held"
        if kind == "not_a_request":
            close_not_a_request(db, req, prefix)
            return "closed"
        if verdict == "edit" and not kind:
            try:
                save_edit(db, req, check["edited_draft"])
            except PipelineError as e:
                hold(db, req, f"edit not saved: {e.code}", prefix)
                return "held"
            if req.status == "blocked":
                if not _revise(db, req, now, prefix):
                    return "held"
                continue
        elif verdict == "approve" and not kind:
            pass
        else:  # fixable: back to the reviser
            if not _revise(db, req, now, prefix):
                return "held"
            continue
        try:
            approve(db, req, reviewer_user(db), now)
        except PipelineError as e:
            if e.code == "blocked_by_value_guard" and _revise(db, req, now, prefix):
                continue
            if req.status != "blocked":
                hold(db, req, f"not sent: {e.code}", prefix)
            return "held"
        kind_ev = "review.edited" if verdict == "edit" else "review.approved"
        accounts.event(db, kind_ev, f"{prefix}: {req.ref} {'edited and ' if verdict == 'edit' else ''}approved by "
                       f"Stip's review check after {revisions_used(db, req)} revision(s)",
                       account_id=req.account_id, request_id=req.id)
        log("review.resolved", ref=req.ref, source=prefix, action=verdict, revisions=revisions_used(db, req))
        return "edited" if verdict == "edit" else "approved"
    hold(db, req, "no passing draft after the allowed revisions", prefix)
    return "held"


def _revise(db: Session, req: RevisionRequest, now: datetime, prefix: str) -> bool:
    """One revision; holds the draft (and returns False) when it can't run."""
    if not can_revise(db, req):
        hold(db, req, "fixes used up: the check still fails after the allowed revisions", prefix)
        return False
    try:
        run_revise(db, req, now)
    except (ReviewRefused, DraftError) as e:
        hold(db, req, f"revision unavailable: {getattr(e, 'code', None) or getattr(e, 'kind', 'error')}", prefix)
        return False
    accounts.event(db, "review.revised", f"{prefix}: {req.ref} redrafted after the check's findings "
                   f"(revision {revisions_used(db, req)})", account_id=req.account_id, request_id=req.id)
    return True
