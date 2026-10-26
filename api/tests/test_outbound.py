"""The outbound adapters: backend selection, and the Resend request shape (no network)."""

from __future__ import annotations

import httpx
import pytest

from stip.config import get_settings
from stip.outbound import base
from stip.outbound.base import FileOutbound, OutMessage, PostmarkOutbound, ResendOutbound, get_outbound


class Captured:
    def __init__(self, status: int = 200, payload: dict | None = None) -> None:
        self.status, self.payload, self.calls = status, payload or {"id": "re_123"}, []

    def __call__(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers})
        return httpx.Response(self.status, json=self.payload, request=httpx.Request("POST", url))


def _use(monkeypatch, **env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    get_settings.cache_clear()


def _msg(**kw) -> OutMessage:
    return OutMessage(to="dana@appraisals.example", subject="Your draft", html="<p>Hi</p>", text="Hi",
                      kind="draft.ready", reply_to="drafts@in.stiphq.com", **kw)


def test_backend_selection(monkeypatch):
    assert isinstance(get_outbound(), FileOutbound)
    _use(monkeypatch, STIP_EMAIL_BACKEND="postmark", POSTMARK_SERVER_TOKEN="pm-test")
    assert isinstance(get_outbound(), PostmarkOutbound)
    _use(monkeypatch, STIP_EMAIL_BACKEND="resend", STIP_RESEND_API_KEY="re_test_key")
    assert isinstance(get_outbound(), ResendOutbound)
    assert get_outbound().name == "resend"


def test_resend_accepts_shared_key_name(monkeypatch):
    _use(monkeypatch, STIP_EMAIL_BACKEND="resend", RESEND_API_KEY="re_shared")
    assert ResendOutbound().api_key == "re_shared"


def test_resend_without_key_refuses(monkeypatch):
    _use(monkeypatch, STIP_EMAIL_BACKEND="resend")
    with pytest.raises(RuntimeError, match="RESEND_API_KEY"):
        ResendOutbound()


def test_resend_request_shape(monkeypatch):
    _use(monkeypatch, STIP_EMAIL_BACKEND="resend", STIP_RESEND_API_KEY="re_test_key",
         STIP_FROM_EMAIL="Stip <drafts@stiphq.com>")
    cap = Captured()
    monkeypatch.setattr(base.httpx, "post", cap)
    msg = _msg(headers={"In-Reply-To": "<abc@stiphq.com>"})
    result = get_outbound().send(msg)

    assert result.provider_id == "re_123"
    (call,) = cap.calls
    assert call["url"] == "https://api.resend.com/emails"
    assert call["headers"]["Authorization"] == "Bearer re_test_key"
    assert call["headers"]["Idempotency-Key"] == msg.message_id.strip("<>")
    body = call["json"]
    assert body["from"] == "Stip <drafts@stiphq.com>"
    assert body["to"] == ["dana@appraisals.example"]
    assert body["reply_to"] == ["drafts@in.stiphq.com"]
    assert body["subject"] == "Your draft" and body["html"] == "<p>Hi</p>" and body["text"] == "Hi"
    assert body["headers"]["Message-ID"] == msg.message_id
    assert body["headers"]["In-Reply-To"] == "<abc@stiphq.com>"
    # Resend tag values allow only letters, digits, _ and -.
    assert body["tags"] == [{"name": "kind", "value": "draft_ready"}]


def test_resend_no_reply_to_omits_field(monkeypatch):
    _use(monkeypatch, STIP_EMAIL_BACKEND="resend", STIP_RESEND_API_KEY="re_test_key")
    cap = Captured()
    monkeypatch.setattr(base.httpx, "post", cap)
    get_outbound().send(OutMessage(to="a@b.example", subject="s", html="h", text="t", kind="magic"))
    assert "reply_to" not in cap.calls[0]["json"]


def test_resend_error_raises(monkeypatch):
    _use(monkeypatch, STIP_EMAIL_BACKEND="resend", STIP_RESEND_API_KEY="re_test_key")
    monkeypatch.setattr(base.httpx, "post", Captured(status=422, payload={"message": "domain not verified"}))
    with pytest.raises(httpx.HTTPStatusError):
        get_outbound().send(_msg())


def test_production_problems_name_resend_key(monkeypatch):
    _use(monkeypatch, STIP_APP_ENV="production", STIP_EMAIL_BACKEND="resend")
    assert any("RESEND_API_KEY" in p for p in get_settings().problems())
    _use(monkeypatch, STIP_RESEND_API_KEY="re_test_key")
    assert not any("RESEND" in p for p in get_settings().problems())
    _use(monkeypatch, STIP_EMAIL_BACKEND="sendgrid")
    assert any("STIP_EMAIL_BACKEND" in p for p in get_settings().problems())
