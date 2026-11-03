"""Stripe webhooks with fixture payloads, signed offline with a test secret."""

from __future__ import annotations

import json
from datetime import timedelta

from stip.models import Account, StripeEvent, User, utcnow

from .conftest import PRICE, emails_of_kind, post_stripe, sign_in, stripe_fixture


def sub_event(evt, action, sub, cust, status="active", metadata=None, price=PRICE, end_days=30, cancel=False,
              ended_at="null"):
    now = utcnow()
    return stripe_fixture(
        "customer_subscription", EVT=evt, ACTION=action, SUB=sub, CUSTOMER=cust, STATUS=status,
        CANCEL_AT_END="true" if cancel else "false", ENDED_AT=ended_at,
        METADATA=json.dumps(metadata if metadata is not None else {"product": "stip"}),
        PERIOD_START=int(now.timestamp()), PERIOD_END=int((now + timedelta(days=end_days)).timestamp()),
        PRICE=price, AMOUNT=2900,
    )


def test_bad_signature_is_rejected(client):
    payload = stripe_fixture("checkout_session_completed", EVT="evt_x", ACCOUNT_ID=1, CUSTOMER="c", SUB="s", EMAIL="a@b.co")
    r = client.post("/stip/stripe/webhook", content=payload, headers={"stripe-signature": "t=1,v1=deadbeef"})
    assert r.status_code == 400


def test_payment_link_checkout_creates_an_account_by_email(client, env, db):
    payload = stripe_fixture("checkout_session_completed_payment_link", EVT="evt_pl", CUSTOMER="cus_pl", SUB="sub_pl",
                             EMAIL="pat@buyer.example", PLINK="plink_123", METADATA=json.dumps({"product": "stip"}))
    assert post_stripe(client, payload).json()["outcome"] == "linked"
    user = db.query(User).filter_by(email="pat@buyer.example").one()
    acct = user.account
    assert acct.stripe_customer_id == "cus_pl" and acct.plan_status == "active" and acct.is_member()
    assert emails_of_kind(env, "welcome")
    # The subscription event that follows sets the paid-through date.
    assert post_stripe(client, sub_event("evt_pl2", "created", "sub_pl", "cus_pl", metadata={})).json()["outcome"] == "subscription_active"
    db.refresh(acct)
    assert acct.paid_through and acct.paid_through > utcnow() + timedelta(days=29)
    # The buyer can sign in with that email and sees a member desk.
    sign_in(client, env, "pat@buyer.example")
    assert client.get("/stip/me").json()["account"]["is_member"]


def test_payment_link_session_without_metadata_is_recognised_by_link_id(client, env, db, monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("STIP_STRIPE_PAYMENT_LINK_ID", "plink_stip")
    get_settings.cache_clear()
    payload = stripe_fixture("checkout_session_completed_payment_link", EVT="evt_pl3", CUSTOMER="cus_3", SUB="sub_3",
                             EMAIL="lee@buyer.example", PLINK="plink_stip", METADATA="{}")
    assert post_stripe(client, payload).json()["outcome"] == "linked"
    other = stripe_fixture("checkout_session_completed_payment_link", EVT="evt_pl4", CUSTOMER="cus_4", SUB="sub_4",
                           EMAIL="someone@cull.example", PLINK="plink_cull", METADATA="{}")
    assert post_stripe(client, other).json()["outcome"] == "ignored_other_product"
    assert db.query(User).filter_by(email="someone@cull.example").count() == 0


def test_other_products_on_the_shared_account_are_ignored(client, env, db):
    cull = stripe_fixture("checkout_session_completed_payment_link", EVT="evt_c1", CUSTOMER="cus_c", SUB="sub_c",
                          EMAIL="vendor@wedding.example", PLINK="plink_cull", METADATA=json.dumps({"product": "cull"}))
    assert post_stripe(client, cull).json()["outcome"] == "ignored_other_product"
    board = sub_event("evt_c2", "updated", "sub_b", "cus_b", metadata={"product": "board"}, price="price_1URLptItIqiu5PpOqZs1FYc4")
    assert post_stripe(client, board).json()["outcome"] == "ignored_other_product"
    assert db.query(Account).count() == 0


def test_cancel_keeps_access_to_period_end_then_ends(client, env, db):
    sign_in(client, env, "dana@appraisals.example")
    acct = db.query(Account).one()
    p = stripe_fixture("checkout_session_completed", EVT="evt_a", ACCOUNT_ID=acct.id, CUSTOMER="cus_a", SUB="sub_a",
                       EMAIL="dana@appraisals.example")
    post_stripe(client, p)
    post_stripe(client, sub_event("evt_b", "updated", "sub_a", "cus_a"))
    # Cancelled from the portal: still active until the period ends.
    post_stripe(client, sub_event("evt_c", "updated", "sub_a", "cus_a", cancel=True))
    db.refresh(acct)
    assert acct.cancel_at_period_end and acct.is_member()
    # Period over: Stripe deletes the subscription.
    ended = int(utcnow().timestamp())
    out = post_stripe(client, sub_event("evt_d", "deleted", "sub_a", "cus_a", status="canceled", end_days=0, ended_at=str(ended)))
    assert out.json()["outcome"] == "subscription_canceled"
    db.refresh(acct)
    assert not acct.is_member()
    # Duplicate delivery is a no-op.
    assert post_stripe(client, sub_event("evt_d", "deleted", "sub_a", "cus_a", status="canceled")).json()["outcome"] == "duplicate"
    assert db.query(StripeEvent).count() == 4


def test_payment_failure_holds_new_requests_and_recovery_releases_them(client, env, db):
    sign_in(client, env, "dana@appraisals.example")
    acct = db.query(Account).one()
    post_stripe(client, stripe_fixture("checkout_session_completed", EVT="e1", ACCOUNT_ID=acct.id, CUSTOMER="cus_f",
                                       SUB="sub_f", EMAIL="dana@appraisals.example"))
    post_stripe(client, sub_event("e2", "updated", "sub_f", "cus_f"))
    client.post("/stip/requests", json={"request": "1. Explain comp 2.", "notes": ""})  # uses no free draft: member
    fail = stripe_fixture("invoice_payment_failed", EVT="e3", CUSTOMER="cus_f", SUB="sub_f", PRICE=PRICE,
                          METADATA=json.dumps({"product": "stip"}))
    assert post_stripe(client, fail).json()["outcome"] == "past_due"
    assert emails_of_kind(env, "payment_failed")
    r = client.post("/stip/requests", json={"request": "1. Correct the year built.", "notes": ""}).json()
    # The free draft is still unused (member requests don't spend it), so this one goes through as the free one.
    assert r["status"] == "In review" and r["is_free"]
    r2 = client.post("/stip/requests", json={"request": "1. Correct the site size.", "notes": ""}).json()
    assert r2["status"] == "Waiting for membership"
    post_stripe(client, sub_event("e4", "updated", "sub_f", "cus_f", status="active"))
    assert client.get(f"/stip/requests/{r2['ref']}").json()["status"] == "In review"
    assert len(emails_of_kind(env, "welcome")) == 1  # welcomed once


def test_checkout_without_stripe_key_falls_back_to_the_payment_link_tied_to_the_account(client, env, db):
    sign_in(client, env, "dana@appraisals.example")
    url = client.post("/stip/billing/checkout").json()["url"]
    acct = db.query(Account).one()
    assert url.startswith("https://buy.stripe.com/fZuaEYaET6Cl3Xa3A00gw04?")
    from stip.security import stripe_ref

    assert f"client_reference_id={stripe_ref(acct.id)}" in url and "prefilled_email=dana%40appraisals.example" in url


def test_checkout_with_stripe_key_creates_a_session_with_metadata(client, env, db, monkeypatch):
    import stripe

    from stip.config import get_settings

    monkeypatch.setenv("STIP_STRIPE_SECRET_KEY", "sk_test_offline")
    get_settings.cache_clear()
    seen = {}

    def fake_create(**kw):
        seen.update(kw)
        return {"url": "https://checkout.stripe.com/c/pay/cs_test_offline"}

    monkeypatch.setattr(stripe.checkout.Session, "create", staticmethod(fake_create))
    sign_in(client, env, "dana@appraisals.example")
    assert client.post("/stip/billing/checkout").json()["url"].startswith("https://checkout.stripe.com/")
    assert seen["mode"] == "subscription" and seen["line_items"] == [{"price": PRICE, "quantity": 1}]
    assert seen["metadata"]["product"] == "stip" and seen["subscription_data"]["metadata"]["product"] == "stip"
    assert seen["client_reference_id"].startswith("stip_") and seen["customer_email"] == "dana@appraisals.example"
    assert "automatic_tax" not in seen


def _link_checkout(evt, cust, sub, email, ref):
    raw = stripe_fixture("checkout_session_completed_payment_link", EVT=evt, CUSTOMER=cust, SUB=sub, EMAIL=email,
                         PLINK="plink_x", METADATA=json.dumps({"product": "stip"}))
    return raw.replace('"client_reference_id": null', json.dumps({"client_reference_id": ref})[1:-1])


def test_a_typed_stip_ref_cannot_attach_a_strangers_payment_to_another_account(client, env, db):
    """Anyone can append ?client_reference_id=stip_<n> to the public link. Unsigned, it must not hand account n
    the membership and send n's owner the welcome; the buyer gets their own account by email."""
    client.post("/stip/intake/form", json={"email": "first@appraise.example", "redacted": True,
                                           "request": "1. Please add the market conditions addendum to the report."})
    victim = db.query(User).filter_by(email="first@appraise.example").one().account
    assert post_stripe(client, _link_checkout("evt_f1", "cus_f", "sub_f", "buyer@other.example",
                                              f"stip_{victim.id}")).json()["outcome"] == "linked"
    db.refresh(victim)
    assert not victim.is_member() and victim.stripe_customer_id is None
    buyer = db.query(User).filter_by(email="buyer@other.example").one().account
    assert buyer.is_member() and buyer.id != victim.id
    assert [m["To"] for m in emails_of_kind(env, "welcome")] == ["buyer@other.example"]


def test_cold_reply_path_free_draft_then_payment_link_with_prospect_ref(client, env, db):
    """A cold-email reply: free draft from the form, then the link with the agency's ref (not an account id), with
    customer.subscription.created arriving before checkout.session.completed. One account, member, one welcome
    carrying the personal address and the billing link. An unsigned stip_<id> whose email matches still links."""
    client.post("/stip/intake/form", json={"email": "ann@appraise.example", "redacted": True,
                                           "request": "1. Please add the market conditions addendum to the report."})
    acct = db.query(User).filter_by(email="ann@appraise.example").one().account
    assert post_stripe(client, sub_event("evt_c1", "created", "sub_c", "cus_c")).json()["outcome"] == \
        "unlinked_waiting_for_checkout"
    assert post_stripe(client, _link_checkout("evt_c2", "cus_c", "sub_c", "Ann@Appraise.example",
                                              "stip_k7m2x9qa")).json()["outcome"] == "linked"
    db.refresh(acct)
    assert acct.is_member() and acct.stripe_subscription_id == "sub_c"
    assert db.query(User).filter_by(email="ann@appraise.example").count() == 1
    (welcome,) = emails_of_kind(env, "welcome")
    body = welcome.get_body(preferencelist=("html",)).get_content()
    assert f"{acct.inbound_localpart}@in.stiphq.com" in body and "/api/billing/portal-start?t=" in body
    # legacy unsigned ref with the owner's own email is still honoured
    client.post("/stip/intake/form", json={"email": "bo@appraise.example", "redacted": True,
                                           "request": "1. Please add the market conditions addendum to the report."})
    bo = db.query(User).filter_by(email="bo@appraise.example").one().account
    post_stripe(client, _link_checkout("evt_c3", "cus_b", "sub_b", "bo@appraise.example", f"stip_{bo.id}"))
    db.refresh(bo)
    assert bo.is_member() and bo.stripe_customer_id == "cus_b"
