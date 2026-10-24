"""The AI spend guard: daily caps on model calls, Stip's own key, and payment-link mode. Offline."""

from __future__ import annotations

from datetime import timedelta

from stip.ai import client as ai_client
from stip.ai.client import StubDraftClient
from stip.ai.drafting import DailyCapReached, calls_today, check_daily_cap
from stip.config import get_settings
from stip.models import Account, AiCall, Event, RevisionRequest, utcnow

from .conftest import ADMIN, emails_of_kind, sign_in


def _cap(monkeypatch, **caps):
    for k, v in caps.items():
        monkeypatch.setenv(f"STIP_AI_DAILY_CAP_{k.upper()}", str(v))
    get_settings.cache_clear()


def test_global_cap_holds_the_request_without_a_model_call(client, env, db, monkeypatch):
    stub = StubDraftClient()
    ai_client.set_client(stub)
    _cap(monkeypatch, **{"global": 0})
    sign_in(client, env, "kim@example.com")
    ref = client.post("/stip/requests", json={"request": "1. Explain comp 3.", "notes": "Pool sale."}).json()["ref"]
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    assert req.status == "queued" and req.error_kind == "daily_cap_global" and req.attempts == 0
    assert stub.calls == 0 and db.query(AiCall).count() == 0
    assert db.query(Event).filter_by(kind="draft.capped", level="alert").count() == 1
    assert len(emails_of_kind(env, "delayed")) == 1
    # Asking again the same day: still no call, no second alert or email.
    client.post("/stip/auth/logout")
    sign_in(client, env, ADMIN)
    client.post(f"/stip/admin/requests/{ref}/retry")
    db.expire_all()
    assert stub.calls == 0 and db.query(Event).filter_by(kind="draft.capped").count() == 1
    assert len(emails_of_kind(env, "delayed")) == 1
    # Cap lifted (or the day turned): it drafts.
    _cap(monkeypatch, **{"global": 30})
    assert client.post(f"/stip/admin/requests/{ref}/retry").json()["internal_status"] == "review"
    assert stub.calls == 1


def test_account_cap_counts_only_that_account_and_only_today(client, env, db, monkeypatch):
    _cap(monkeypatch, per_account=2, **{"global": 3})
    a, b = Account(inbound_localpart="capa-001"), Account(inbound_localpart="capb-002")
    db.add_all([a, b])
    db.flush()
    now = utcnow()

    def req(acct):
        r = RevisionRequest(account_id=acct.id, source="form", deliver_to="x@example.com", due_at=now, ref=f"S{acct.id}{now.microsecond}")
        db.add(r)
        db.flush()
        return r

    ra, rb = req(a), req(b)
    db.add(AiCall(request_id=ra.id, model="m", prompt_version="v", created_at=now - timedelta(days=1)))  # yesterday
    db.add(AiCall(request_id=ra.id, model="m", prompt_version="v", ok=False, created_at=now))  # failed ones count
    db.add(AiCall(request_id=ra.id, model="m", prompt_version="v", created_at=now))
    db.flush()
    assert calls_today(db, account_id=a.id, now=now) == 2 and calls_today(db, now=now) == 2
    try:
        check_daily_cap(db, ra, now)
        raise AssertionError("account cap not enforced")
    except DailyCapReached as e:
        assert e.kind == "daily_cap_account"
    check_daily_cap(db, rb, now)  # another appraiser is fine
    db.add(AiCall(request_id=rb.id, model="m", prompt_version="v", created_at=now))
    db.flush()
    try:
        check_daily_cap(db, rb, now)
        raise AssertionError("global cap not enforced")
    except DailyCapReached as e:
        assert e.kind == "daily_cap_global"


def test_stip_key_wins_over_the_shared_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "shared")
    monkeypatch.setenv("STIP_ANTHROPIC_API_KEY", "stip-only")
    get_settings.cache_clear()
    assert get_settings().anthropic_api_key == "stip-only"
    monkeypatch.delenv("STIP_ANTHROPIC_API_KEY")
    get_settings.cache_clear()
    assert get_settings().anthropic_api_key == "shared"


def test_production_accepts_payment_link_mode(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("STIP_INBOUND_WEBHOOK_TOKEN", "x" * 32)
    monkeypatch.setenv("STIP_STRIPE_SECRET_KEY", "")
    monkeypatch.setenv("STIP_STRIPE_PAYMENT_LINK_ID", "")
    monkeypatch.setenv("STIP_STRIPE_PORTAL_LOGIN_URL", "")
    get_settings.cache_clear()
    assert any(p.startswith("STIP_STRIPE_SECRET_KEY") for p in get_settings().problems())
    monkeypatch.setenv("STIP_STRIPE_PAYMENT_LINK_ID", "plink_1URLqGItIqiu5PpOmY2atyg7")
    monkeypatch.setenv("STIP_STRIPE_PORTAL_LOGIN_URL", "https://billing.stripe.com/p/login/test")
    get_settings.cache_clear()
    assert get_settings().problems() == []


def test_portal_goes_to_the_login_page_without_a_key(client, env, db, monkeypatch):
    from stip import billing

    monkeypatch.setenv("STIP_STRIPE_PORTAL_LOGIN_URL", "https://billing.stripe.com/p/login/test")
    get_settings.cache_clear()
    sign_in(client, env, "pat@example.com")
    acct = db.query(Account).order_by(Account.id.desc()).first()
    acct.stripe_customer_id = "cus_test"
    db.flush()
    assert billing.portal_url(acct) == "https://billing.stripe.com/p/login/test?prefilled_email=pat%40example.com"


def test_emails_without_an_address_drop_it_cleanly(monkeypatch):
    from stip.outbound.templates import footer_line

    monkeypatch.setenv("STIP_BUSINESS_ADDRESS", "")
    get_settings.cache_clear()
    assert footer_line() == "Stip, drafts@stiphq.com"
    assert "STIP_BUSINESS_ADDRESS" not in get_settings().problems()
