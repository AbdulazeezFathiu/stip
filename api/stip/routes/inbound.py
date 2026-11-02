"""Email in (Postmark inbound webhook) and the site's free-draft form. Both feed pipeline.intake()."""

from __future__ import annotations

import base64
import hmac
import json
import re

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import accounts
from ..config import get_settings
from ..db import get_db
from ..deps import client_ip
from ..inbound.postmark import ADAPTERS
from ..inbound.split import classify, first_name_from, looks_like_request, split_body
from ..log import log
from ..mailer import notice
from ..models import Account, InboundMessage, OutboundEmail, RevisionRequest
from ..pipeline import draft_in_background, intake
from ..ratelimit import limiter

router = APIRouter(prefix="/stip", tags=["inbound"])
EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MAX_REQUEST_CHARS = 50_000
MAX_NOTES_CHARS = 20_000


def _check_basic(request: Request) -> None:
    s = get_settings()
    if not s.inbound_basic_user:
        return
    header = request.headers.get("authorization", "")
    try:
        scheme, _, value = header.partition(" ")
        user, _, pw = base64.b64decode(value).decode().partition(":")
    except Exception:  # noqa: BLE001
        raise HTTPException(401, "auth")
    if scheme.lower() != "basic" or not (
        hmac.compare_digest(user, s.inbound_basic_user) and hmac.compare_digest(pw, s.inbound_basic_password)
    ):
        raise HTTPException(401, "auth")


async def _read_limited(request: Request, limit: int) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise HTTPException(413, "too_large")
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise HTTPException(413, "too_large")
    return body


def _route(db: Session, recipients: list[str]) -> tuple[str, Account | None]:
    """('shared', None) | ('personal', account) | ('unknown', None)"""
    s = get_settings()
    our_domains = {s.inbound_domain.lower(), s.reply_email.rsplit("@", 1)[-1].lower()}
    for addr in recipients:
        local, _, domain = addr.partition("@")
        local = local.split("+", 1)[0].lower()
        if domain.lower() not in our_domains:
            continue
        if local in s.shared_localparts:
            return "shared", None
        acct = db.query(Account).filter(Account.inbound_localpart == local).first()
        if acct:
            return "personal", acct
    return "unknown", None


@router.post("/inbound/{provider}")
async def inbound_webhook(provider: str, request: Request, tasks: BackgroundTasks, token: str = "",
                          db: Session = Depends(get_db)):
    """Register as https://<host>/stip/inbound/postmark?token=<STIP_INBOUND_WEBHOOK_TOKEN>
    (optionally also with basic auth: STIP_INBOUND_BASIC_USER / _PASSWORD)."""
    s = get_settings()
    supplied = token or request.headers.get("x-stip-inbound-token", "")
    if not supplied or not hmac.compare_digest(supplied, s.inbound_webhook_token):
        raise HTTPException(404, "not_found")
    _check_basic(request)
    adapter = ADAPTERS.get(provider)
    if adapter is None:
        raise HTTPException(404, "unknown_provider")
    if not limiter.allow(f"inbound:{provider}", s.inbound_rate_per_minute, 60):
        raise HTTPException(429, "too_many_requests")
    body = await _read_limited(request, s.inbound_max_bytes)
    try:
        msg = adapter.parse(json.loads(body))
    except (ValueError, json.JSONDecodeError):
        raise HTTPException(400, "bad_payload")

    route, account = _route(db, msg.to_emails)
    if route == "unknown":
        accounts.event(db, "inbound.unrouted", "Email to an address we don't recognise; not stored", level="alert")
        db.commit()
        log("inbound.unrouted", provider=provider)
        return {"ok": True, "result": "unrouted"}

    if not limiter.allow(f"sender:{msg.from_email}", s.inbound_rate_per_sender_hour, 3600):
        accounts.event(db, "inbound.rate_limited", "Sender over the hourly limit; message dropped", level="alert",
                       account_id=account.id if account else None)
        db.commit()
        return {"ok": True, "result": "rate_limited"}

    sender_user = accounts.find_user(db, msg.from_email) if msg.from_email else None
    known_ids = {
        r.message_id for r in db.query(OutboundEmail.message_id).filter(OutboundEmail.to_email == msg.from_email).all()
    }
    kind = classify(msg, known_ids)
    if kind == "request" and not looks_like_request(msg.subject, msg.text_body or msg.stripped_reply or ""):
        kind = "not_a_request"  # a cold pitch or spam: no account, no draft, no model call, no auto-reply

    if route == "shared" and account is None:
        if sender_user:
            account = sender_user.account
        elif kind == "request" and msg.from_email:
            sender_user, _ = accounts.get_or_create(db, msg.from_email, first_name_from(msg.from_name))
            account = sender_user.account

    stored = InboundMessage(
        account_id=account.id if account else None, provider=provider, provider_message_id=msg.message_id,
        from_email=msg.from_email, to_email=",".join(msg.to_emails)[:320], kind=kind,
        attachment_names=msg.attachment_names, subject=msg.subject, text_body=msg.text_body,
        html_body=msg.html_body, raw=msg.raw,
    )
    db.add(stored)
    db.flush()

    if kind == "not_a_request":
        if sender_user:  # someone we already know: tell them, in case they meant to send a request
            notice(db, to=msg.from_email, kind="unreadable", subject="We couldn't find the request text",
                   title="Nothing to draft yet", preheader="Paste the request text into an email or the dashboard.",
                   paragraphs=[
                       "Your email reached Stip, but we couldn't find the text of a revision request in it.",
                       "Attachments aren't read. Paste the request text into the body of an email, or into the dashboard, with a few lines of notes.",
                   ], account=account)
        accounts.event(db, "inbound.not_a_request", "Email with no revision request in it (not drafted, no reply)",
                       account_id=account.id if account else None)
        db.commit()
        log("inbound.not_a_request", provider=provider, known_sender=bool(sender_user))
        return {"ok": True, "result": "not_a_request"}

    if kind in ("cancel", "remove"):
        accounts.event(db, f"inbound.{kind}", f"'{kind}' reply received by email; act on it in Stripe or the list",
                       level="alert", account_id=account.id if account else None)
        db.commit()
        return {"ok": True, "result": kind}

    if kind == "feedback":
        ref = re.search(r"\bST-\d{4,}\b", msg.subject or "")
        q = db.query(RevisionRequest).filter(RevisionRequest.status == "sent")
        if account:
            q = q.filter(RevisionRequest.account_id == account.id)
        target = q.filter(RevisionRequest.ref == ref.group(0)).first() if ref else None
        target = target or q.order_by(RevisionRequest.sent_at.desc()).first()
        if target and target.text_deleted_at is None:
            target.feedback = (msg.stripped_reply or msg.text_body or "")[:4000]
        accounts.event(db, "inbound.feedback", f"Reply to a draft{' (' + target.ref + ')' if target else ''}",
                       account_id=account.id if account else None, request_id=target.id if target else None)
        db.commit()
        return {"ok": True, "result": "feedback"}

    parts = split_body(msg.text_body, msg.subject)
    owner = accounts.owner_of(db, account)
    deliver_to = owner.email if route == "personal" else (parts.deliver_to or msg.from_email)
    if len(re.sub(r"Email subject:.*", "", parts.request).strip()) < 20:
        notice(db, to=deliver_to, kind="unreadable", subject="We couldn't find the request text",
               title="Nothing to draft yet", preheader="Paste the request text into an email or the dashboard.",
               paragraphs=[
                   "Your email reached Stip, but we couldn't find the text of a revision request in it.",
                   "Attachments aren't read. Paste the request text into the body of an email, or into the dashboard, with a few lines of notes.",
               ], account=account)
        accounts.event(db, "inbound.empty", "Email without request text (attachments not read)", level="alert",
                       account_id=account.id)
        db.commit()
        return {"ok": True, "result": "empty"}

    req = intake(
        db, account=account, deliver_to=deliver_to, source="email",
        request_text=parts.request[:MAX_REQUEST_CHARS], notes=parts.notes[:MAX_NOTES_CHARS],
        form_type=parts.form, client_due=parts.due,
        first_name=(sender_user.first_name if sender_user else "") or first_name_from(msg.from_name)
        or (owner.first_name if owner else ""),
        inbound=stored,
    )
    if msg.attachment_names:
        req.warnings = list(req.warnings or []) + ["attachments_not_read"]
        accounts.event(db, "inbound.attachments", f"{req.ref}: {len(msg.attachment_names)} attachment(s) not read",
                       level="alert", account_id=account.id, request_id=req.id)
    db.commit()
    if req.status == "queued":
        tasks.add_task(draft_in_background, req.id)
    return {"ok": True, "result": "request", "ref": req.ref}


class FormIn(BaseModel):
    form: str = "Not sure"
    due: str = ""
    email: str = ""
    request: str = ""
    notes: str = ""
    redacted: bool = False


@router.post("/intake/form")
def intake_form(body: FormIn, request: Request, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """The site's free-draft form, when NEXT_PUBLIC_INTAKE_ENDPOINT points here."""
    s = get_settings()
    email = body.email.strip().lower()
    if not limiter.allow(f"form-ip:{client_ip(request)}", s.form_rate_per_hour, 3600):
        raise HTTPException(429, "too_many_requests")
    if not EMAIL.match(email):
        raise HTTPException(422, "email_required")
    if not body.request.strip():
        raise HTTPException(422, "request_required")
    if not body.redacted:
        raise HTTPException(422, "redaction_not_confirmed")
    if len(body.request) > MAX_REQUEST_CHARS or len(body.notes) > MAX_NOTES_CHARS:
        raise HTTPException(413, "too_long")
    if not limiter.allow(f"form-email:{email}", s.form_rate_per_hour, 3600):
        raise HTTPException(429, "too_many_requests")
    user, _ = accounts.get_or_create(db, email)
    req = intake(
        db, account=user.account, deliver_to=email, source="form", request_text=body.request, notes=body.notes,
        form_type=body.form, client_due=body.due, first_name=user.first_name,
    )
    db.commit()
    if req.status == "queued":
        tasks.add_task(draft_in_background, req.id)
    return {"ok": True, "ref": req.ref}
