"""Send through the outbound adapter and record delivery (never the body)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from .config import get_settings
from .log import log
from .models import Account, OutboundEmail, RevisionRequest
from .outbound.base import OutMessage, get_outbound
from .outbound.templates import Rendered, render_notice
from .security import sign_link


def send(db: Session, *, to: str, rendered: Rendered, kind: str, account: Account | None = None,
         request: RevisionRequest | None = None) -> OutboundEmail:
    s = get_settings()
    msg = OutMessage(to=to, subject=rendered.subject, html=rendered.html, text=rendered.text, kind=kind,
                     reply_to=s.reply_email)
    result = get_outbound().send(msg)
    rec = OutboundEmail(
        account_id=account.id if account else None,
        request_id=request.id if request else None,
        kind=kind,
        to_email=to,
        message_id=msg.message_id,
        provider_id=result.provider_id,
    )
    db.add(rec)
    db.flush()
    log("email.sent", kind=kind, ref=request.ref if request else None, account_id=account.id if account else None,
        provider=get_outbound().name)
    return rec


def site(path: str = "") -> str:
    return get_settings().site_url.rstrip("/") + path


def checkout_link(account: Account) -> str:
    """A link in an email that starts a Stripe Checkout tied to this account."""
    return site(f"/api/billing/start?t={sign_link('checkout', account.id)}")


def portal_link(account: Account) -> str:
    return site(f"/api/billing/portal-start?t={sign_link('portal', account.id)}")


def personal_address(account: Account) -> str:
    return f"{account.inbound_localpart}@{get_settings().inbound_domain}"


def notice(db: Session, *, to: str, kind: str, subject: str, title: str, preheader: str, paragraphs: list[str],
           facts: list[tuple[str, str]] | None = None, button: tuple[str, str] | None = None,
           footer_reason: str = "You got this email because you sent Stip a revision request.",
           account: Account | None = None, request: RevisionRequest | None = None) -> OutboundEmail:
    rendered = render_notice(subject=subject, title=title, preheader=preheader, paragraphs=paragraphs, facts=facts,
                             button=button, footer_reason=footer_reason)
    return send(db, to=to, rendered=rendered, kind=kind, account=account, request=request)
