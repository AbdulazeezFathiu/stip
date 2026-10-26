"""Retention, as the site promises it.

Site (Privacy): "We delete your request and the draft from our own systems within 7 days of sending the
draft, unless you ask us to keep the reply in your library." Draft email: "Stip will delete this request
and draft from its own systems on {{DELETE_ON}}". The copy also says the email providers keep copies for up to
30 days (Resend, emails Stip sends) and 45 days (Postmark inbound, emails sent to Stip); that is their retention, not
this module's. Self-serve section: "Your reply library keeps only the reply
text you choose to save, and you can delete it at any time."

So, per request, `delete_after` is set to (sent_at + 7 days - RETENTION_SAFETY_MINUTES) when the draft
is sent. The job runs every JOB_INTERVAL_SECONDS (15 min by default, well inside the safety margin) and,
for every request past `delete_after`, clears:
  request text, notes, the redaction mapping, the generated and edited draft, the guard excerpts,
  any feedback text, and the raw inbound email (subject, bodies, provider JSON).
A reply saved to the library is a separate copy of the reply text only, so it survives; the request does not.
Requests that never get a draft (held for payment, closed by the admin) get the same 7 days from when
they were closed, so nothing is kept longer than a sent one. Feedback and cancel emails are cleared 7 days
after arrival. Every deletion writes a DeletionLog row and a log line with ids and field names only.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .config import get_settings
from .log import log
from .models import DeletionLog, InboundMessage, RevisionRequest, utcnow

REQUEST_FIELDS = ("request_text", "notes_text", "redactions", "draft", "draft_edited", "guard", "feedback", "review_check")
INBOUND_FIELDS = ("subject", "text_body", "html_body", "raw")


def _clear_inbound(msg: InboundMessage, now: datetime) -> list[str]:
    cleared = [f for f in INBOUND_FIELDS if getattr(msg, f) is not None]
    for f in INBOUND_FIELDS:
        setattr(msg, f, None)
    msg.attachment_names = []
    msg.deleted_at = now
    return cleared


def delete_request_text(db: Session, req: RevisionRequest, reason: str, now: datetime | None = None) -> DeletionLog:
    now = now or utcnow()
    cleared = [f for f in REQUEST_FIELDS if getattr(req, f) is not None]
    for f in REQUEST_FIELDS:
        setattr(req, f, None)
    if req.inbound_message_id:
        msg = db.get(InboundMessage, req.inbound_message_id)
        if msg and msg.deleted_at is None:
            cleared += [f"inbound.{f}" for f in _clear_inbound(msg, now)]
    req.text_deleted_at = now
    entry = DeletionLog(
        request_id=req.id, ref=req.ref, account_id=req.account_id, reason=reason,
        basis_at=req.sent_at or req.closed_at or req.received_at, due_at=req.delete_after, fields=cleared,
        deleted_at=now,
    )
    db.add(entry)
    db.flush()
    # Late = past the promise itself (basis + 7 days), not just past our earlier target.
    basis = req.sent_at or req.closed_at
    late = bool(basis and now > basis + timedelta(days=get_settings().retention_days))
    log("retention.deleted", ref=req.ref, reason=reason, fields=cleared, late=late)
    return entry


def run_retention(db: Session, now: datetime | None = None) -> dict:
    now = now or utcnow()
    s = get_settings()
    due = (
        db.query(RevisionRequest)
        .filter(RevisionRequest.text_deleted_at.is_(None), RevisionRequest.delete_after.is_not(None),
                RevisionRequest.delete_after <= now)
        .all()
    )
    n_req = 0
    for req in due:
        delete_request_text(db, req, reason="retention_7d", now=now)
        n_req += 1

    # Inbound emails that never became a request (feedback, cancel, remove, ignored).
    cutoff = now - timedelta(days=s.retention_days) + timedelta(minutes=s.retention_safety_minutes)
    orphans = (
        db.query(InboundMessage)
        .filter(InboundMessage.deleted_at.is_(None), InboundMessage.received_at <= cutoff,
                InboundMessage.kind != "request")
        .all()
    )
    n_in = 0
    for msg in orphans:
        cleared = _clear_inbound(msg, now)
        db.add(DeletionLog(request_id=None, ref="", account_id=msg.account_id, reason=f"inbound_{msg.kind}_7d",
                           basis_at=msg.received_at, fields=[f"inbound.{f}" for f in cleared], deleted_at=now))
        n_in += 1
    db.flush()
    if n_req or n_in:
        log("retention.run", requests=n_req, inbound=n_in)
    return {"requests": n_req, "inbound": n_in}
