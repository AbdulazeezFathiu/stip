"""Stripe: Checkout Sessions created by the API, the customer portal, and webhooks that set entitlement.

The Stripe account (The Meridian Intelligence) is shared with other products (Cull, Board, Tab, Wend),
so every webhook is first checked to be about Stip: metadata product=stip (set on our Checkout Sessions
and subscriptions, and on the Stip payment link's subscriptions), our price id, a client_reference_id
of the form stip_<account id>, or a customer/subscription we already know. Everything else is ignored.

Payment-link checkouts (no account yet) create or link an account by the buyer's email.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.parse import urlencode

from sqlalchemy.orm import Session

from . import accounts
from .config import get_settings
from .log import log
from .mailer import notice, portal_link, site
from .models import Account, StripeEvent, User, utcnow
from .pipeline import on_membership_started
from .security import read_stripe_ref, stripe_ref

HANDLED = {
    "checkout.session.completed",
    "customer.subscription.created",
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "invoice.payment_failed",
}


class BillingError(Exception):
    pass


def _stripe():
    import stripe

    s = get_settings()
    if not s.stripe_secret_key:
        raise BillingError("stripe_not_configured")
    return stripe, s.stripe_secret_key


def _ts(v) -> datetime | None:
    if not v:
        return None
    return datetime.fromtimestamp(int(v), tz=timezone.utc)


# ---------------------------------------------------------------- checkout and portal


def checkout_url(db: Session, account: Account, user: User) -> str:
    s = get_settings()
    ref = stripe_ref(account.id)
    if not s.stripe_secret_key or not s.stripe_price_id:
        if not s.stripe_payment_link:
            raise BillingError("stripe_not_configured")
        # Payment Links accept these two parameters, so even the fallback ties the payment to the account.
        return s.stripe_payment_link + "?" + urlencode({"prefilled_email": user.email, "client_reference_id": ref})
    stripe, key = _stripe()
    params: dict = dict(
        mode="subscription",
        line_items=[{"price": s.stripe_price_id, "quantity": 1}],
        client_reference_id=ref,
        metadata={"product": s.stripe_product_tag, "account_id": str(account.id)},
        subscription_data={"metadata": {"product": s.stripe_product_tag, "account_id": str(account.id)}},
        success_url=site("/dashboard?paid=1"),
        cancel_url=site("/dashboard"),
        allow_promotion_codes=False,
    )
    if account.stripe_customer_id:
        params["customer"] = account.stripe_customer_id
    else:
        params["customer_email"] = user.email
    session = stripe.checkout.Session.create(api_key=key, **params)
    log("billing.checkout_created", account_id=account.id)
    return session["url"]


def portal_url(account: Account) -> str:
    if not account.stripe_customer_id:
        return site("/settings")
    s = get_settings()
    if not s.stripe_secret_key and s.stripe_portal_login_url:
        # payment-link mode: Stripe's portal login page (they confirm their email there)
        email = next((u.email for u in account.users if u.email), "")
        return s.stripe_portal_login_url + ("?" + urlencode({"prefilled_email": email}) if email else "")
    stripe, key = _stripe()
    session = stripe.billing_portal.Session.create(
        api_key=key, customer=account.stripe_customer_id, return_url=site("/settings")
    )
    return session["url"]


# ---------------------------------------------------------------- webhooks


def verify(payload: bytes, signature: str | None) -> dict:
    import stripe

    s = get_settings()
    if not s.stripe_webhook_secret:
        raise BillingError("webhook_secret_not_configured")
    try:
        stripe.Webhook.construct_event(payload, signature, s.stripe_webhook_secret)
    except (stripe.SignatureVerificationError, ValueError) as e:  # type: ignore[attr-defined]
        raise BillingError("bad_signature") from e
    return json.loads(payload)


def _meta(obj: dict) -> dict:
    return obj.get("metadata") or {}


def _price_ids(sub: dict) -> set[str]:
    return {((it.get("price") or {}).get("id") or "") for it in ((sub.get("items") or {}).get("data") or [])}


def _account_from_ref(db: Session, ref: str | None, buyer_email: str | None = None) -> Account | None:
    """The account a checkout's client_reference_id names. Signed refs (stip_<id>_<mac>, made by checkout_url)
    are trusted. An unsigned stip_<id> can be typed onto the public payment link by anyone, so it only counts
    when the buyer's email belongs to that account; otherwise the payment is linked by the buyer's email."""
    parsed = read_stripe_ref(ref)
    if parsed is None:
        return None
    account_id, signed = parsed
    account = db.get(Account, account_id)
    if account is None or signed:
        return account
    email = (buyer_email or "").strip().lower()
    if email and any((u.email or "").lower() == email for u in account.users):
        return account
    log("billing.ref_ignored", level="warning", reason="unsigned_ref_email_mismatch")
    return None


def _account_by_ids(db: Session, *, account_id=None, customer=None, subscription=None) -> Account | None:
    if account_id and str(account_id).isdigit():
        a = db.get(Account, int(account_id))
        if a:
            return a
    if subscription:
        a = db.query(Account).filter(Account.stripe_subscription_id == subscription).first()
        if a:
            return a
    if customer:
        a = db.query(Account).filter(Account.stripe_customer_id == customer).first()
        if a:
            return a
    return None


def _is_stip_session(db: Session, session: dict) -> bool:
    s = get_settings()
    if _meta(session).get("product") == s.stripe_product_tag:
        return True
    if (session.get("client_reference_id") or "").startswith("stip_"):
        return True
    if s.stripe_payment_link_id and session.get("payment_link") == s.stripe_payment_link_id:
        return True
    if session.get("customer") and _account_by_ids(db, customer=session.get("customer")):
        return True
    # A payment-link session without metadata: ask Stripe for the subscription, when we can.
    if session.get("subscription") and s.stripe_secret_key:
        try:
            stripe, key = _stripe()
            sub = stripe.Subscription.retrieve(session["subscription"], api_key=key)
            return _is_stip_subscription(db, sub.to_dict() if hasattr(sub, "to_dict") else dict(sub))
        except Exception:  # noqa: BLE001 - treat as not ours; logged below
            log("billing.lookup_failed", level="warning", kind="subscription")
    return False


def _is_stip_subscription(db: Session, sub: dict) -> bool:
    s = get_settings()
    if _meta(sub).get("product") == s.stripe_product_tag:
        return True
    if s.stripe_price_id and s.stripe_price_id in _price_ids(sub):
        return True
    return bool(_account_by_ids(db, subscription=sub.get("id")))


def _period_end(sub: dict) -> datetime | None:
    # Newer API versions keep current_period_end on the subscription items.
    end = sub.get("current_period_end")
    if not end:
        items = (sub.get("items") or {}).get("data") or []
        ends = [it.get("current_period_end") for it in items if it.get("current_period_end")]
        end = max(ends) if ends else None
    return _ts(end)


def _apply_subscription(db: Session, account: Account, sub: dict, deleted: bool = False) -> None:
    was_member = account.is_member()
    account.stripe_subscription_id = sub.get("id") or account.stripe_subscription_id
    if sub.get("customer"):
        account.stripe_customer_id = sub["customer"]
    account.cancel_at_period_end = bool(sub.get("cancel_at_period_end"))
    end = _period_end(sub)
    if deleted or sub.get("status") == "canceled":
        account.plan_status = "canceled"
        ended = _ts(sub.get("ended_at")) or utcnow()
        account.paid_through = min(end, ended) if end else ended
    else:
        account.plan_status = sub.get("status") or account.plan_status
        if account.plan_status in ("active", "trialing") and end:
            account.paid_through = end
    db.flush()
    _after_change(db, account, was_member)


def _after_change(db: Session, account: Account, was_member: bool) -> None:
    now_member = account.is_member()
    if now_member and not was_member:
        accounts.event(db, "billing.member", "Membership active", account_id=account.id)
        on_membership_started(db, account)
    elif was_member and not now_member:
        accounts.event(db, "billing.ended", f"Membership ended ({account.plan_status})", account_id=account.id)


def _link_by_email(db: Session, email: str, name: str = "") -> Account:
    first = (name or "").split()[0] if (name or "").split() else ""
    user, created = accounts.get_or_create(db, email, first_name=first)
    if created:
        accounts.event(db, "billing.account_from_payment_link", "Account created from a Stripe payment",
                       account_id=user.account_id)
    return user.account


def handle_event(db: Session, event: dict) -> str:
    evt_id = event.get("id") or ""
    etype = event.get("type") or ""
    if evt_id and db.get(StripeEvent, evt_id):
        return "duplicate"
    outcome = _dispatch(db, etype, (event.get("data") or {}).get("object") or {})
    if evt_id:
        db.add(StripeEvent(id=evt_id, type=etype, outcome=outcome))
    db.flush()
    log("billing.webhook", type=etype, outcome=outcome)
    return outcome


def _dispatch(db: Session, etype: str, obj: dict) -> str:
    if etype not in HANDLED:
        return "ignored_type"

    if etype == "checkout.session.completed":
        if obj.get("mode") != "subscription":
            return "ignored_mode"
        if not _is_stip_session(db, obj):
            return "ignored_other_product"
        buyer_email = (obj.get("customer_details") or {}).get("email") or obj.get("customer_email")
        account = _account_from_ref(db, obj.get("client_reference_id"), buyer_email) or _account_by_ids(
            db, account_id=_meta(obj).get("account_id"), customer=obj.get("customer"),
            subscription=obj.get("subscription"),
        )
        if account is None:
            details = obj.get("customer_details") or {}
            email = details.get("email") or obj.get("customer_email")
            if not email:
                accounts.event(db, "billing.unlinked", "Stip checkout with no email", level="alert")
                return "unlinked"
            account = _link_by_email(db, email, details.get("name") or "")
        was_member = account.is_member()
        account.stripe_customer_id = obj.get("customer") or account.stripe_customer_id
        account.stripe_subscription_id = obj.get("subscription") or account.stripe_subscription_id
        synced = False
        if account.stripe_subscription_id and get_settings().stripe_secret_key:
            try:
                stripe, key = _stripe()
                sub = stripe.Subscription.retrieve(account.stripe_subscription_id, api_key=key)
                _apply_subscription(db, account, sub.to_dict() if hasattr(sub, "to_dict") else dict(sub))
                synced = True
            except Exception:  # noqa: BLE001
                log("billing.lookup_failed", level="warning", kind="subscription")
        if not synced and obj.get("payment_status") in ("paid", "no_payment_required"):
            account.plan_status = "active"
            db.flush()
            _after_change(db, account, was_member)
        return "linked"

    if etype.startswith("customer.subscription."):
        if not _is_stip_subscription(db, obj):
            return "ignored_other_product"
        account = _account_by_ids(db, account_id=_meta(obj).get("account_id"), customer=obj.get("customer"),
                                  subscription=obj.get("id"))
        if account is None and get_settings().stripe_secret_key and obj.get("customer"):
            try:
                stripe, key = _stripe()
                cust = stripe.Customer.retrieve(obj["customer"], api_key=key)
                if cust.get("email"):
                    account = _link_by_email(db, cust["email"], cust.get("name") or "")
            except Exception:  # noqa: BLE001
                log("billing.lookup_failed", level="warning", kind="customer")
        if account is None:
            return "unlinked_waiting_for_checkout"
        _apply_subscription(db, account, obj, deleted=etype.endswith(".deleted"))
        return f"subscription_{account.plan_status}"

    if etype == "invoice.payment_failed":
        sub_id = obj.get("subscription") or (
            ((obj.get("parent") or {}).get("subscription_details") or {}).get("subscription")
        )
        meta = ((obj.get("parent") or {}).get("subscription_details") or {}).get("metadata") or {}
        lines = (obj.get("lines") or {}).get("data") or []
        line_prices = {
            ((l.get("price") or {}).get("id") or ((l.get("pricing") or {}).get("price_details") or {}).get("price") or "")
            for l in lines
        }
        account = _account_by_ids(db, customer=obj.get("customer"), subscription=sub_id)
        s = get_settings()
        if account is None:
            if meta.get("product") == s.stripe_product_tag or (s.stripe_price_id and s.stripe_price_id in line_prices):
                return "unlinked"
            return "ignored_other_product"
        was_member = account.is_member()
        account.plan_status = "past_due"
        db.flush()
        accounts.event(db, "billing.payment_failed", "Payment failed; new requests are held until it is fixed",
                       level="alert", account_id=account.id)
        owner = accounts.owner_of(db, account)
        if owner:
            notice(
                db, to=owner.email, kind="payment_failed", subject="Your Stip payment didn't go through",
                title="Payment didn't go through",
                preheader="Update your card to keep drafts coming.",
                paragraphs=[
                    "Stripe couldn't take this month's $29 for your founding membership.",
                    "Update your card on the billing page. Until then, new requests are held, not drafted. Nothing you sent is lost.",
                ],
                button=("Update your card", portal_link(account)),
                footer_reason="You got this email because you are a Stip founding member.",
                account=account,
            )
        _after_change(db, account, was_member)
        return "past_due"
    return "ignored_type"
