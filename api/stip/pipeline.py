"""The flow every request takes, whichever way it came in (email, the site's form, the dashboard).

  intake    -> redact (identifiers out, mapping stored) -> entitlement (member / first free / hold)
  draft     -> Claude, from redacted text only -> value guard -> review queue (review or blocked)
  approve   -> the agency's reviewer (or an admin) edits and approves; guard must pass -> restore identifiers -> email
  retention -> request, notes, mapping, draft and raw email deleted within 7 days of sending
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from . import accounts
from .ai.client import DraftError
from .ai.drafting import NOT_A_REQUEST, PROMPT_VERSION, DailyCapReached, check_daily_cap, run_draft
from .config import get_settings
from .db import session_scope
from .guard import check_draft, request_warnings
from .log import log
from .mailer import checkout_link, notice, personal_address, portal_link, send, site
from .models import Account, InboundMessage, RevisionRequest, User, utcnow
from .outbound.templates import count_flags, render_draft_ready, render_welcome
from .redact import describe, redact, restore
from .timeutil import due_for, fmt_ct, fmt_date_long, fmt_date_short

OPEN_STATUSES = ("queued", "drafting", "failed", "review", "blocked")
MAX_AUTO_ATTEMPTS = 3


class PipelineError(Exception):
    def __init__(self, code: str, status: int = 400):
        super().__init__(code)
        self.code = code
        self.status = status


def retention_deadline(basis: datetime) -> datetime:
    s = get_settings()
    return basis + timedelta(days=s.retention_days) - timedelta(minutes=s.retention_safety_minutes)


# ---------------------------------------------------------------- intake


def intake(
    db: Session,
    *,
    account: Account,
    deliver_to: str,
    source: str,
    request_text: str,
    notes: str = "",
    form_type: str = "Not sure",
    client_due: str = "",
    first_name: str = "",
    inbound: InboundMessage | None = None,
    now: datetime | None = None,
) -> RevisionRequest:
    now = now or utcnow()
    due_at, same_day = due_for(now)
    red = redact(request_text, notes)
    req = RevisionRequest(
        account_id=account.id,
        inbound_message_id=inbound.id if inbound else None,
        source=source,
        form_type=form_type if form_type in ("UAD 3.6", "UAD 2.6", "Not sure") else "Not sure",
        client_due=(client_due or "")[:120],
        deliver_to=deliver_to,
        first_name=first_name,
        received_at=now,
        due_at=due_at,
        same_day=same_day,
        request_text=red.texts[0],
        notes_text=red.texts[1],
        redactions=red.mapping,
        redaction_counts=red.counts,
    )
    db.add(req)
    db.flush()
    req.ref = f"ST-{1000 + req.id}"

    if account.is_member(now):
        req.status = "queued"
    elif account.free_draft_available:
        req.status = "queued"
        req.is_free = True
        account.free_draft_request_id = req.id
    else:
        req.status = "held_payment"
        req.closed_at = now
        req.delete_after = retention_deadline(now)

    accounts.event(db, "request.received", f"{req.ref} via {source}; redacted {req.redaction_counts or 'nothing'}",
                   account_id=account.id, request_id=req.id)
    log("request.received", ref=req.ref, source=source, status=req.status, same_day=same_day,
        redactions=req.redaction_counts)

    if req.status == "held_payment":
        _payment_needed_email(db, req, account)
    else:
        _received_email(db, req, account)
    return req


def _received_email(db: Session, req: RevisionRequest, account: Account) -> None:
    removed = describe(req.redactions)
    paras = [
        f"Got it. Your drafted reply for {req.ref} is due back by {fmt_ct(req.due_at)}.",
        "Every draft is checked line by line against your request and notes before it reaches you.",
    ]
    if removed:
        paras.append(f"Before drafting, Stip removed {removed} from what the AI model sees. They are put back in the draft you receive.")
    notice(
        db, to=req.deliver_to, kind="received", subject=f"Got it: {req.ref}, due {fmt_ct(req.due_at)}",
        title="Request received", preheader=f"{req.ref} is in. Due back {fmt_ct(req.due_at)}.", paragraphs=paras,
        facts=[("Request", req.ref), ("Received", fmt_ct(req.received_at)), ("Due back", fmt_ct(req.due_at))],
        account=account, request=req,
    )


def _payment_needed_email(db: Session, req: RevisionRequest, account: Account) -> None:
    notice(
        db, to=req.deliver_to, kind="payment_needed", subject=f"{req.ref} is waiting: your free draft is used",
        title="Your free draft is used",
        preheader="Become a founding member and this request goes straight into drafting.",
        paragraphs=[
            "Thank you for sending another request. Your first draft was the free one, so this one is on hold.",
            "Founding membership is $29 a month, cancel any time. Once you join, this request goes straight into drafting, and every request after it too.",
            "If you don't join, Stip deletes the request from its own systems within 7 days. Our email providers keep copies for a limited time, then delete them: up to 30 days for emails we send you, and up to 45 days for emails you send us.",
        ],
        facts=[("Request", req.ref), ("Received", fmt_ct(req.received_at))],
        button=("Become a founding member", checkout_link(account)),
        account=account, request=req,
    )


# ---------------------------------------------------------------- drafting


def draft_request(db: Session, req: RevisionRequest, now: datetime | None = None) -> RevisionRequest:
    """Run the model on the redacted text, then the value guard. Never fails silently."""
    now = now or utcnow()
    if req.status not in ("queued", "failed"):
        raise PipelineError("not_draftable", 409)
    try:
        check_daily_cap(db, req, now)
    except DailyCapReached as e:
        # The spend guard: no model call, no attempt used. It waits as queued; the worker looks again every
        # 10 minutes (no cost) and drafts it once the UTC day turns. Alert once, tell the appraiser once.
        if req.error_kind != e.kind:
            accounts.event(db, "draft.capped", f"{req.ref}: daily AI cap reached ({e.kind}); waiting",
                           level="alert", account_id=req.account_id, request_id=req.id)
            log("ai.cap", level="warning", ref=req.ref, kind=e.kind)
        req.status = "queued"
        req.error_kind = e.kind
        req.last_attempt_at = now
        if not req.delay_notice_sent:
            _delay_email(db, req)
            req.delay_notice_sent = True
        db.flush()
        return req
    req.status = "drafting"
    req.attempts += 1
    req.last_attempt_at = now
    db.flush()
    try:
        draft = run_draft(db, req)
    except DraftError as e:
        if e.kind == NOT_A_REQUEST:
            close_not_a_request(db, req, now)
            return req
        req.status = "failed"
        req.error_kind = e.kind
        accounts.event(db, "draft.failed", f"{req.ref}: drafting failed ({e.kind}), attempt {req.attempts}",
                       level="alert", account_id=req.account_id, request_id=req.id)
        if not req.delay_notice_sent:
            _delay_email(db, req)
            req.delay_notice_sent = True
        db.flush()
        return req
    req.error_kind = None
    req.prompt_version = PROMPT_VERSION
    req.draft = draft
    req.draft_edited = None
    _apply_guard(db, req, draft)
    req.item_count = len(draft["items"])
    req.flag_count = count_flags(draft)
    db.flush()
    return req


def close_not_a_request(db: Session, req: RevisionRequest, now: datetime | None = None, *, reply: bool = True) -> None:
    """Close a request the model found nothing to answer in. No retry, no "delayed" email, the free draft stays
    unused, and the stats stop counting it as a free-draft request. `reply` sends one short note asking for the
    request text (the sender passed the inbound vocabulary screen, so they may be a real appraiser)."""
    now = now or utcnow()
    req.status = "rejected"
    req.error_kind = NOT_A_REQUEST
    req.closed_at = now
    req.delete_after = retention_deadline(now)
    account = req.account
    if req.is_free and account.free_draft_request_id == req.id:
        account.free_draft_request_id = None
    if reply:
        notice(db, to=req.deliver_to, kind="unreadable", subject=f"About {req.ref}: we couldn't find a request",
               title="Nothing to draft yet",
               preheader="Paste the revision request text and a few lines of notes.",
               paragraphs=[
                   f"Your email ({req.ref}) reached Stip, but we couldn't find a revision request in it to draft a reply to.",
                   "Paste the reviewer's request text into the body of an email, or into the dashboard, with a few lines of notes. Attachments aren't read. Your free draft is still unused.",
               ], facts=[("Request", req.ref)], account=account, request=req)
    accounts.event(db, "request.not_a_request", f"{req.ref}: no revision request in it; closed without a draft",
                   account_id=req.account_id, request_id=req.id)
    log("request.not_a_request", ref=req.ref)
    db.flush()


def _apply_guard(db: Session, req: RevisionRequest, draft: dict) -> None:
    result = check_draft(draft, notes=req.notes_text or "")
    req.guard = result.as_dict()
    kept = [w for w in (req.warnings or []) if not w.startswith("request_value_pressure")]
    req.warnings = kept + request_warnings(req.request_text or "", draft)
    was_blocked = req.status == "blocked"
    req.status = "blocked" if result.blocked else "review"
    if result.blocked and not was_blocked:
        accounts.event(db, "draft.blocked",
                       f"{req.ref}: value guard blocked the draft ({len(result.findings)} finding(s))",
                       level="alert", account_id=req.account_id, request_id=req.id)
        log("guard.blocked", ref=req.ref, findings=len(result.findings), rules=[f.rule for f in result.findings])
    elif not result.blocked:
        log("guard.passed", ref=req.ref, allowed=len(result.allowed))


def _delay_email(db: Session, req: RevisionRequest) -> None:
    notice(
        db, to=req.deliver_to, kind="delayed", subject=f"{req.ref} is delayed",
        title="Your draft is delayed",
        preheader=f"{req.ref} is taking longer than usual. Nothing is lost.",
        paragraphs=[
            f"Drafting {req.ref} hit a problem on our side. Nothing is lost, and we've been alerted.",
            f"We're working to get it to you by {fmt_ct(req.due_at)}. If it will be later than that, we'll tell you.",
            "If your client's deadline is tight, reply to this email and say so.",
        ],
        facts=[("Request", req.ref), ("Due back", fmt_ct(req.due_at))],
        account=req.account, request=req,
    )


def draft_in_background(request_id: int) -> None:
    with session_scope() as db:
        req = db.get(RevisionRequest, request_id)
        if req and req.status in ("queued",):
            draft_request(db, req)


# ---------------------------------------------------------------- review


def save_edit(db: Session, req: RevisionRequest, draft: dict) -> RevisionRequest:
    if req.status not in ("review", "blocked"):
        raise PipelineError("not_in_review", 409)
    from .ai.drafting import validate

    try:
        clean = validate(draft)
    except DraftError as e:
        raise PipelineError("bad_draft", 422) from e
    req.draft_edited = clean
    _apply_guard(db, req, clean)
    req.item_count = len(clean["items"])
    req.flag_count = count_flags(clean)
    db.flush()
    return req


def approve(db: Session, req: RevisionRequest, admin: User, now: datetime | None = None) -> RevisionRequest:
    """Re-check the guard on the final text, restore identifiers, send, start the 7-day clock."""
    now = now or utcnow()
    if req.status == "blocked":
        raise PipelineError("blocked_by_value_guard", 409)
    if req.status != "review":
        raise PipelineError("not_in_review", 409)
    draft = req.current_draft
    result = check_draft(draft, notes=req.notes_text or "")
    if result.blocked:  # defensive: status says review but text says otherwise
        req.guard = result.as_dict()
        req.status = "blocked"
        db.flush()
        raise PipelineError("blocked_by_value_guard", 409)

    restored = restore_draft(draft, req.redactions)
    delete_after = retention_deadline(now)
    account = req.account
    removed = describe(req.redactions)
    redaction_note = (
        f"Before drafting, Stip removed {removed} from what the AI model saw. They are restored in the reply above."
        if removed else ""
    )
    rendered = render_draft_ready(
        draft=restored,
        first_name=req.first_name or (accounts.owner_of(db, account).first_name if account else ""),
        ref=req.ref,
        received_at=fmt_ct(req.received_at),
        returned_at=fmt_ct(now),
        delete_on=fmt_date_long(delete_after),
        free=req.is_free and not account.is_member(now),
        checkout_link=checkout_link(account),
        portal_link=portal_link(account),
        redaction_note=redaction_note,
        late_note=(f"Sorry this is later than we promised: it was due {fmt_ct(req.due_at)}. Thank you for waiting."
                   if now > req.due_at else ""),
    )
    send(db, to=req.deliver_to, rendered=rendered, kind="draft", account=account, request=req)
    req.status = "sent"
    req.approved_by = admin.id
    req.approved_at = now
    req.sent_at = now
    req.closed_at = now
    req.delete_after = delete_after
    accounts.event(db, "draft.sent", f"{req.ref} approved and sent; deletion due {fmt_date_short(delete_after)}",
                   account_id=req.account_id, request_id=req.id)
    log("draft.sent", ref=req.ref, items=req.item_count, flags=req.flag_count, late=now > req.due_at)
    db.flush()
    return req


def restore_draft(draft: dict, mapping: list[dict] | None) -> dict:
    return {
        "opening": restore(draft.get("opening", ""), mapping),
        "items": [
            {**it, "title": restore(it.get("title", ""), mapping), "condition": restore(it.get("condition", ""), mapping),
             "response": restore(it.get("response", ""), mapping)}
            for it in draft.get("items") or []
        ],
        "closing": restore(draft.get("closing", ""), mapping),
    }


def reject(db: Session, req: RevisionRequest, admin: User, message: str = "", now: datetime | None = None) -> RevisionRequest:
    now = now or utcnow()
    if req.status not in OPEN_STATUSES + ("held_payment",):
        raise PipelineError("not_open", 409)
    req.status = "rejected"
    req.closed_at = now
    req.delete_after = retention_deadline(now)
    account = req.account
    if req.is_free and account.free_draft_request_id == req.id:
        account.free_draft_request_id = None  # the free draft wasn't delivered, so it isn't used
    if message.strip():
        notice(db, to=req.deliver_to, kind="closed", subject=f"About {req.ref}", title="About your request",
               preheader=f"A note about {req.ref}.", paragraphs=[p for p in message.strip().split("\n\n") if p.strip()],
               facts=[("Request", req.ref)], account=account, request=req)
    accounts.event(db, "request.rejected", f"{req.ref} closed without a draft by admin", account_id=req.account_id,
                   request_id=req.id)
    db.flush()
    return req


# ---------------------------------------------------------------- billing hooks


def on_membership_started(db: Session, account: Account, now: datetime | None = None) -> list[RevisionRequest]:
    """Welcome email once, then release anything held for payment into drafting."""
    now = now or utcnow()
    if account.welcomed_at is None:
        user = accounts.owner_of(db, account)
        rendered = render_welcome(
            first_name=user.first_name if user else "",
            personal_address=personal_address(account),
            next_billing=fmt_date_short(account.paid_through) or "see your billing page",
            portal_link=portal_link(account),
            dashboard_url=site("/dashboard"),
        )
        send(db, to=user.email, rendered=rendered, kind="welcome", account=account)
        account.welcomed_at = now
    released = []
    held = (
        db.query(RevisionRequest)
        .filter(RevisionRequest.account_id == account.id, RevisionRequest.status == "held_payment",
                RevisionRequest.text_deleted_at.is_(None))
        .all()
    )
    for req in held:
        req.status = "queued"
        req.closed_at = None
        req.delete_after = None
        req.received_at = now  # the clock for the same-day rule starts when it can be worked on
        req.due_at, req.same_day = due_for(now)
        accounts.event(db, "request.released", f"{req.ref} released into drafting after payment",
                       account_id=account.id, request_id=req.id)
        _received_email(db, req, account)
        released.append(req)
    db.flush()
    return released


def retry_failed(db: Session, now: datetime | None = None) -> int:
    """Worker: retry failed drafts (max MAX_AUTO_ATTEMPTS, 10 minutes apart) and stray queued ones."""
    now = now or utcnow()
    n = 0
    for req in db.query(RevisionRequest).filter(RevisionRequest.status.in_(("failed", "queued"))).all():
        if req.status == "failed" and req.attempts >= MAX_AUTO_ATTEMPTS:
            continue
        if req.status == "queued" and now - req.received_at < timedelta(minutes=5):
            continue  # its background task is still on it
        if req.last_attempt_at and now - req.last_attempt_at < timedelta(minutes=10):
            continue
        draft_request(db, req, now)
        n += 1
    return n
