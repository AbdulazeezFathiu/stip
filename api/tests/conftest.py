from __future__ import annotations

import email
import hashlib
import hmac
import json
import os
import re
import time
from email import policy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

API = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
DEMO = API.parent / "demo"

WEBHOOK_SECRET = "whsec_test_offline_only"
PRICE = "price_1URLprItIqiu5PpOewXljkED"
ADMIN = "subomi@example.com"


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    # TEST_DATABASE_URL=postgresql://... runs the same suite against Postgres.
    monkeypatch.setenv("DATABASE_URL", os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("SESSION_SECRET", "test-secret-key-0123456789abcdef0123456789")
    monkeypatch.setenv("STIP_SITE_URL", "https://stiphq.com")
    monkeypatch.setenv("STIP_ADMIN_EMAILS", ADMIN)
    monkeypatch.setenv("STIP_FOUNDER_NAME", "Sam Example")
    monkeypatch.setenv("STIP_BUSINESS_ADDRESS", "1 Example St, Austin, TX 78701")
    monkeypatch.setenv("STIP_REPLY_EMAIL", "drafts@stiphq.com")
    monkeypatch.setenv("STIP_INBOUND_DOMAIN", "in.stiphq.com")
    monkeypatch.setenv("STIP_INBOUND_WEBHOOK_TOKEN", "test-inbound-token")
    monkeypatch.setenv("STIP_EMAIL_BACKEND", "file")
    monkeypatch.setenv("STIP_EMAIL_OUTBOX_DIR", str(tmp_path / "outbox"))
    monkeypatch.setenv("STIP_AI_BACKEND", "stub")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    for name in ("STIP_ANTHROPIC_API_KEY", "STIP_RESEND_API_KEY", "RESEND_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("STIP_STRIPE_SECRET_KEY", "")
    monkeypatch.setenv("STIP_STRIPE_WEBHOOK_SECRET", WEBHOOK_SECRET)
    monkeypatch.setenv("STIP_STRIPE_PRICE_ID", PRICE)
    monkeypatch.setenv("STIP_STRIPE_PAYMENT_LINK", "https://buy.stripe.com/fZuaEYaET6Cl3Xa3A00gw04")
    monkeypatch.setenv("STIP_RUN_SCHEDULER", "0")
    monkeypatch.setenv("STIP_HOLIDAYS", "")

    from stip.ai import client as ai_client
    from stip.config import get_settings
    from stip.db import reset_engine
    from stip.outbound import base as outbound
    from stip.outbound import templates
    from stip.ratelimit import limiter

    get_settings.cache_clear()
    templates._load.cache_clear()
    reset_engine()
    limiter.reset()
    ai_client.set_client(None)
    ai_client._stub_singleton = None
    outbound.set_outbound(None)
    yield tmp_path
    ai_client.set_client(None)
    reset_engine()
    get_settings.cache_clear()


@pytest.fixture
def client(env):
    from app import create_app

    if os.environ.get("TEST_DATABASE_URL"):
        from stip.db import Base, create_schema, get_engine

        create_schema()
        Base.metadata.drop_all(get_engine())
        Base.metadata.create_all(get_engine())
    with TestClient(create_app(), base_url="https://testserver") as c:
        yield c


@pytest.fixture
def db(client):
    from stip.db import SessionLocal

    s = SessionLocal()
    yield s
    s.close()


# ---------------------------------------------------------------- helpers


def outbox(env_path: Path) -> list[email.message.EmailMessage]:
    folder = env_path / "outbox"
    if not folder.exists():
        return []
    files = sorted(folder.glob("*.eml"), key=lambda p: p.stat().st_mtime_ns)
    return [email.message_from_bytes(p.read_bytes(), policy=policy.default) for p in files]


def emails_of_kind(env_path: Path, kind: str) -> list[email.message.EmailMessage]:
    folder = env_path / "outbox"
    files = sorted(folder.glob(f"*-{kind}.eml"), key=lambda p: p.stat().st_mtime_ns) if folder.exists() else []
    return [email.message_from_bytes(p.read_bytes(), policy=policy.default) for p in files]


def html_of(msg) -> str:
    return msg.get_body(preferencelist=("html",)).get_content()


def text_of(msg) -> str:
    return msg.get_body(preferencelist=("plain",)).get_content()


def sign_in(client: TestClient, env_path: Path, address: str) -> dict:
    r = client.post("/stip/auth/magic", json={"email": address})
    assert r.status_code == 200, r.text
    link = emails_of_kind(env_path, "magic_link")[-1]
    token = re.search(r"/login\?token=([\w\-]+)", text_of(link)).group(1)
    r = client.post("/stip/auth/verify", json={"token": token})
    assert r.status_code == 200, r.text
    return r.json()


def demo_sample(n: int) -> dict:
    path = sorted(DEMO.glob(f"0{n}-*.md"))[0]
    t = path.read_text()
    req = re.search(r"## The revision request.*?```\n(.*?)```", t, re.S).group(1)
    notes = re.search(r"## The appraiser's notes.*?\n\n(.*?)\n## ", t, re.S).group(1)
    draft = re.search(r"## Draft reply\n\n(.*?)\n## ", t, re.S).group(1)
    draft = "\n".join(l[2:] if l.startswith("> ") else l.lstrip(">") for l in draft.splitlines())
    return {"request": req, "notes": notes, "draft": draft, "name": path.stem}


def postmark_payload(*, to: str, from_email: str, from_name: str = "Dana Appraiser", subject: str = "Fwd: Revision request",
                     text: str, message_id: str = "pm-1", headers: list | None = None,
                     attachments: list | None = None) -> dict:
    return {
        "From": from_email,
        "FromName": from_name,
        "FromFull": {"Email": from_email, "Name": from_name, "MailboxHash": ""},
        "To": to,
        "ToFull": [{"Email": to, "Name": "", "MailboxHash": ""}],
        "CcFull": [],
        "OriginalRecipient": to,
        "Subject": subject,
        "MessageID": message_id,
        "ReplyTo": "",
        "MailboxHash": "",
        "Date": "Fri, 16 Oct 2026 14:00:00 +0000",
        "TextBody": text,
        "HtmlBody": "",
        "StrippedTextReply": "",
        "Tag": "",
        "Headers": headers or [],
        "Attachments": attachments or [],
    }


def forward_body(notes: str, request: str) -> str:
    return f"{notes}\n\n---------- Forwarded message ---------\nFrom: Review Desk <review@amc.example>\nDate: Thu, Oct 15, 2026\nSubject: Revision request\n\n{request}"


def stripe_sign(payload: str, secret: str = WEBHOOK_SECRET) -> str:
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.{payload}".encode(), hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def stripe_fixture(name: str, **subs) -> str:
    raw = (FIXTURES / "stripe" / f"{name}.json").read_text()
    for k, v in subs.items():
        raw = raw.replace("{{" + k + "}}", str(v))
    json.loads(raw)
    return raw


def post_stripe(client: TestClient, payload: str):
    return client.post("/stip/stripe/webhook", content=payload,
                       headers={"stripe-signature": stripe_sign(payload), "content-type": "application/json"})
