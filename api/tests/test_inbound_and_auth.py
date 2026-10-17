from __future__ import annotations

import base64

from stip.models import Event, InboundMessage, LoginToken, RevisionRequest

from .conftest import ADMIN, emails_of_kind, postmark_payload, sign_in

INBOUND = "/stip/inbound/postmark?token=test-inbound-token"


def test_wrong_token_is_404(client):
    r = client.post("/stip/inbound/postmark?token=nope", json=postmark_payload(to="drafts@stiphq.com", from_email="a@b.co", text="x"))
    assert r.status_code == 404


def test_basic_auth_when_configured(client, monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("STIP_INBOUND_BASIC_USER", "postmark")
    monkeypatch.setenv("STIP_INBOUND_BASIC_PASSWORD", "s3cret")
    get_settings.cache_clear()
    p = postmark_payload(to="drafts@stiphq.com", from_email="a@b.co", text="1. Explain comp 2, please, in detail.")
    assert client.post(INBOUND, json=p).status_code == 401
    good = "Basic " + base64.b64encode(b"postmark:s3cret").decode()
    assert client.post(INBOUND, json=p, headers={"Authorization": good}).status_code == 200


def test_size_limit(client, monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("STIP_INBOUND_MAX_BYTES", "2000")
    get_settings.cache_clear()
    p = postmark_payload(to="drafts@stiphq.com", from_email="a@b.co", text="x" * 5000)
    assert client.post(INBOUND, json=p).status_code == 413


def test_rate_limit(client, monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("STIP_INBOUND_RATE_PER_MINUTE", "2")
    get_settings.cache_clear()
    p = postmark_payload(to="nobody@elsewhere.example", from_email="a@b.co", text="x")
    assert client.post(INBOUND, json=p).status_code == 200
    assert client.post(INBOUND, json=p).status_code == 200
    assert client.post(INBOUND, json=p).status_code == 429


def test_unrouted_mail_is_not_stored(client, db):
    p = postmark_payload(to="dana-zzz@in.stiphq.com", from_email="a@b.co", text="1. Explain comp 2 in detail please.")
    assert client.post(INBOUND, json=p).json()["result"] == "unrouted"
    assert db.query(InboundMessage).count() == 0
    assert db.query(Event).filter_by(kind="inbound.unrouted").count() == 1


def test_attachments_are_recorded_by_name_only(client, env, db):
    p = postmark_payload(
        to="drafts@stiphq.com", from_email="a@b.co",
        text="Loan: 7781234\n1. Please explain why comp 2 is over a mile away.",
        attachments=[{"Name": "conditions.pdf", "Content": base64.b64encode(b"%PDF-secret").decode(),
                      "ContentType": "application/pdf", "ContentLength": 11}],
    )
    ref = client.post(INBOUND, json=p).json()["ref"]
    msg = db.query(InboundMessage).one()
    assert msg.attachment_names == ["conditions.pdf"]
    assert "Content" not in msg.raw["Attachments"][0]
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    assert "attachments_not_read" in req.warnings


def test_email_with_no_request_text_gets_a_helpful_reply(client, env, db):
    p = postmark_payload(to="drafts@stiphq.com", from_email="a@b.co", subject="Fwd: conditions", text="see attached")
    assert client.post(INBOUND, json=p).json()["result"] == "empty"
    assert emails_of_kind(env, "unreadable")
    assert db.query(RevisionRequest).count() == 0


def test_magic_link_is_single_use_and_admin_gets_admin(client, env, db):
    out = sign_in(client, env, ADMIN)
    assert out["redirect"] == "/admin"
    assert client.get("/stip/admin/queue").status_code == 200
    token = db.query(LoginToken).one()
    assert token.used_at is not None
    # The raw token is never stored, only its hash.
    link_text = emails_of_kind(env, "magic_link")[-1].get_body(preferencelist=("plain",)).get_content()
    raw = link_text.split("token=")[1].split()[0]
    assert raw != token.token_hash and len(token.token_hash) == 64
    assert client.post("/stip/auth/verify", json={"token": raw}).status_code == 400


def test_non_admin_cannot_see_the_queue_or_other_accounts(client, env, db):
    sign_in(client, env, "a@one.example")
    ref = client.post("/stip/requests", json={"request": "1. Explain comp 2.", "notes": ""}).json()["ref"]
    assert client.get("/stip/admin/queue").status_code == 403
    client.post("/stip/auth/logout")
    sign_in(client, env, "b@two.example")
    assert client.get(f"/stip/requests/{ref}").status_code == 404
    client.post("/stip/auth/logout")
    assert client.get("/stip/me").status_code == 401


def test_session_cookie_is_httponly(client, env):
    client.post("/stip/auth/magic", json={"email": "a@b.co"})
    raw = emails_of_kind(env, "magic_link")[-1].get_body(preferencelist=("plain",)).get_content().split("token=")[1].split()[0]
    r = client.post("/stip/auth/verify", json={"token": raw})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
