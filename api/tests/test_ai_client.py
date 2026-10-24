"""The production client, with the SDK replaced by a fake. Nothing here touches the network."""

from __future__ import annotations

import json
from types import SimpleNamespace

import anthropic
import pytest

from stip.ai.client import DRAFT_SCHEMA, AnthropicDraftClient, DraftError
from stip.ai.drafting import load_prompt

GOOD = {"opening": "Thanks.", "items": [{"no": "1", "title": "t", "condition": "c", "group": "quick_fix", "page": "",
                                          "response": "Corrected."}], "closing": ""}


class FakeMessages:
    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.behaviour(kwargs)


class FakeAnthropic:
    last = None

    def __init__(self, behaviour):
        self.behaviour = behaviour

    def __call__(self, **client_kwargs):
        self.client_kwargs = client_kwargs
        self.messages = FakeMessages(self.behaviour)
        self.beta = SimpleNamespace(messages=FakeMessages(self.behaviour))
        FakeAnthropic.last = self
        return self


def ok_response(kwargs):
    return SimpleNamespace(stop_reason="end_turn", model=kwargs["model"],
                           content=[SimpleNamespace(type="text", text=json.dumps(GOOD))],
                           usage=SimpleNamespace(input_tokens=1200, output_tokens=300))


@pytest.fixture
def configured(monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-offline")
    monkeypatch.setenv("STIP_AI_TIMEOUT_SECONDS", "90")
    monkeypatch.setenv("STIP_AI_MAX_RETRIES", "4")
    get_settings.cache_clear()


def test_request_shape(configured, monkeypatch):
    fake = FakeAnthropic(ok_response)
    monkeypatch.setattr(anthropic, "Anthropic", fake)
    c = AnthropicDraftClient()
    out = c.complete(system=load_prompt(), user="<request>\n1. x\n</request>", model="claude-sonnet-5-5")
    assert fake.client_kwargs == {"api_key": "sk-ant-test-offline", "timeout": 90.0, "max_retries": 4}
    kw = fake.beta.messages.kwargs
    assert kw["model"] == "claude-sonnet-5-5"
    assert kw["output_config"] == {"format": {"type": "json_schema", "schema": DRAFT_SCHEMA}, "effort": "medium"}
    assert kw["max_tokens"] == 8000
    assert kw["fallbacks"] == "default" and kw["betas"] == ["server-side-fallback-2026-07-01"]
    assert "thinking" not in kw and "temperature" not in kw
    assert out.data == GOOD and out.input_tokens == 1200 and out.output_tokens == 300


def test_refusal_and_errors_become_draft_errors(configured, monkeypatch):
    def refusal(kwargs):
        return SimpleNamespace(stop_reason="refusal", model="m", content=[], usage=SimpleNamespace(input_tokens=1, output_tokens=0))

    monkeypatch.setattr(anthropic, "Anthropic", FakeAnthropic(refusal))
    with pytest.raises(DraftError) as e:
        AnthropicDraftClient().complete(system="s", user="u", model="m")
    assert e.value.kind == "refusal"

    def timeout(kwargs):
        raise anthropic.APITimeoutError(request=None)

    monkeypatch.setattr(anthropic, "Anthropic", FakeAnthropic(timeout))
    with pytest.raises(DraftError) as e:
        AnthropicDraftClient().complete(system="s", user="u", model="m")
    assert e.value.kind == "timeout"


def test_missing_key_is_reported_not_raised_silently(monkeypatch):
    with pytest.raises(DraftError) as e:
        AnthropicDraftClient()
    assert e.value.kind == "not_configured"


def test_prompt_is_versioned_and_states_the_boundary():
    p = load_prompt("draft-v1")
    assert "Never state, change, suggest, defend, argue for, support or restate the opinion of value" in p
    assert "[INDEPENDENCE CONCERN: review before replying]" in p
    assert "—" not in p


def test_bundled_email_templates_match_the_kit():
    """stip/emails/ ships inside the package (it moves to the shared host); it must equal web/emails/."""
    from pathlib import Path

    pkg = Path(__file__).resolve().parent.parent / "stip" / "emails"
    kit = Path(__file__).resolve().parent.parent.parent / "web" / "emails"
    if not kit.exists():
        pytest.skip("not inside the Stip kit repo")
    names = sorted(p.name for p in kit.glob("*.html"))
    assert names == sorted(p.name for p in pkg.glob("*.html"))
    for n in names:
        assert (pkg / n).read_bytes() == (kit / n).read_bytes(), n
