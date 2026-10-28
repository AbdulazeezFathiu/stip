"""Model clients. `AnthropicDraftClient` is production; `StubDraftClient` is for tests and offline runs.

Every call: timeout and retries (SDK-level, `AI_TIMEOUT_SECONDS` / `AI_MAX_RETRIES`), structured JSON
output, and a refusal check. Errors are raised as `DraftError` with a short `kind` code; callers never
see or log customer text from here.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

from ..config import get_settings

DRAFT_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "opening": {"type": "string"},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "no": {"type": "string"},
                    "title": {"type": "string"},
                    "condition": {"type": "string"},
                    "group": {"type": "string", "enum": ["answered", "quick_fix", "needs_input", "independence"]},
                    "page": {"type": "string"},
                    "response": {"type": "string"},
                },
                "required": ["no", "title", "condition", "group", "page", "response"],
                "additionalProperties": False,
            },
        },
        "closing": {"type": "string"},
    },
    "required": ["opening", "items", "closing"],
    "additionalProperties": False,
}


REVIEW_CHECKS = ("matches_request", "matches_notes", "no_value_change", "no_invented_facts", "flags_where_needed",
                 "redaction_ok", "plain_wording")

REVIEW_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["approve", "edit", "escalate"]},
        "checks": {
            "type": "object",
            "properties": {k: {"type": "boolean"} for k in REVIEW_CHECKS},
            "required": list(REVIEW_CHECKS),
            "additionalProperties": False,
        },
        "reasons": {"type": "array", "items": {"type": "string"}},
        "edits": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"target": {"type": "string"}, "text": {"type": "string"}},
                "required": ["target", "text"],
                "additionalProperties": False,
            },
        },
        "escalate_reason": {"type": "string"},
        "escalate_kind": {"type": "string", "enum": ["", "fixable", "not_a_request", "unsafe"]},
    },
    "required": ["verdict", "checks", "reasons", "edits", "escalate_reason", "escalate_kind"],
    "additionalProperties": False,
}


class DraftError(Exception):
    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


@dataclass
class Completion:
    data: dict
    input_tokens: int
    output_tokens: int
    model: str


class DraftClient(Protocol):
    def complete(self, *, system: str, user: str, model: str, schema: dict | None = None,
                 max_tokens: int | None = None, effort: str | None = None) -> Completion: ...


class AnthropicDraftClient:
    def __init__(self) -> None:
        import anthropic

        s = get_settings()
        if not s.anthropic_api_key:
            raise DraftError("not_configured")
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(
            api_key=s.anthropic_api_key, timeout=s.ai_timeout_seconds, max_retries=s.ai_max_retries
        )

    def complete(self, *, system: str, user: str, model: str, schema: dict | None = None,
                 max_tokens: int | None = None, effort: str | None = None) -> Completion:
        """Defaults are the draft's (DRAFT_SCHEMA, STIP_AI_MAX_TOKENS, STIP_AI_EFFORT); the review check passes its own."""
        a = self._anthropic
        s = get_settings()
        kwargs: dict = dict(
            model=model,
            max_tokens=max_tokens or s.ai_max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"format": {"type": "json_schema", "schema": schema or DRAFT_SCHEMA}},
        )
        effort = s.ai_effort if effort is None else effort
        if effort:
            kwargs["output_config"]["effort"] = effort
        try:
            if s.ai_server_fallbacks:
                resp = self._client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs
                )
            else:
                resp = self._client.messages.create(**kwargs)
        except a.APITimeoutError as e:
            raise DraftError("timeout") from e
        except a.RateLimitError as e:
            raise DraftError("rate_limited") from e
        except a.AuthenticationError as e:
            raise DraftError("auth") from e
        except a.BadRequestError as e:
            raise DraftError("bad_request") from e
        except a.APIStatusError as e:
            raise DraftError(f"api_{e.status_code}") from e
        except a.APIConnectionError as e:
            raise DraftError("connection") from e

        if resp.stop_reason == "refusal":
            raise DraftError("refusal")
        if resp.stop_reason == "max_tokens":
            raise DraftError("max_tokens")
        text = next((b.text for b in resp.content if getattr(b, "type", "") == "text"), "")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise DraftError("bad_json") from e
        return Completion(
            data=data,
            input_tokens=getattr(resp.usage, "input_tokens", 0) or 0,
            output_tokens=getattr(resp.usage, "output_tokens", 0) or 0,
            model=getattr(resp, "model", model) or model,
        )


_ITEM_RE = re.compile(r"^\s*(?:(\d{1,2})[.)]|([A-Za-z])[.)])\s+(.*)$")


def _tag(user: str, name: str) -> str:
    m = re.search(rf"<{name}>\n?(.*?)\n?</{name}>", user, re.S)
    return m.group(1).strip() if m else ""


class StubDraftClient:
    """Deterministic, offline. Splits the request into its numbered items and answers each with
    the appraiser's notes and [APPRAISER: ...] flags. Never writes about value.

    `fixed` returns a canned draft instead (tests use it to feed the guard a bad draft);
    `fail_with` raises DraftError(kind) to exercise the failure path.
    """

    def __init__(self, fixed: dict | None = None, fail_with: str | None = None) -> None:
        self.fixed = fixed
        self.fail_with = fail_with
        self.calls = 0
        self.last_user: str | None = None
        self.last_system: str | None = None

    def complete(self, *, system: str, user: str, model: str, schema: dict | None = None,
                 max_tokens: int | None = None, effort: str | None = None) -> Completion:
        self.calls += 1
        self.last_user = user
        self.last_system = system
        if self.fail_with:
            raise DraftError(self.fail_with)
        if schema is not None and schema is not DRAFT_SCHEMA:  # the review check: a clean approve
            return Completion(data={"verdict": "approve", "checks": {k: True for k in REVIEW_CHECKS},
                                    "reasons": ["stub: every item matches the request and notes"],
                                    "edits": [], "escalate_reason": ""},
                              input_tokens=len(user) // 4, output_tokens=60, model="stub")
        if self.fixed is not None:
            return Completion(data=json.loads(json.dumps(self.fixed)), input_tokens=100, output_tokens=50, model="stub")
        request = _tag(user, "request")
        notes = _tag(user, "notes")
        items: list[dict] = []
        cur: dict | None = None
        for line in request.splitlines():
            m = _ITEM_RE.match(line)
            if m:
                cur = {"no": m.group(1) or m.group(2), "lines": [m.group(3).strip()]}
                items.append(cur)
            elif cur is not None and line.strip():
                cur["lines"].append(line.strip())
        if not items:
            items = [{"no": "1", "lines": [request.strip()[:400]]}]
        out = []
        note_lines = [n.strip("-* ").strip() for n in notes.splitlines() if n.strip()]
        for it in items:
            cond = " ".join(it["lines"])
            pressure = bool(re.search(r"(target value|come in at|needs? to (?:hit|reach)|value (?:is )?too low)", cond, re.I))
            if pressure:
                out.append(
                    {
                        "no": it["no"],
                        "title": "Possible independence concern",
                        "condition": cond,
                        "group": "independence",
                        "page": "",
                        "response": "[INDEPENDENCE CONCERN: review before replying] A formal reconsideration of value has its own process through the lender.",
                    }
                )
                continue
            words = [w.lower() for w in re.findall(r"[A-Za-z]{5,}", cond)][:6]
            hits = [n for n in note_lines if any(w in n.lower() for w in words)][:2]
            response = " ".join(hits) if hits else ""
            response = (response + " " if response else "") + "[APPRAISER: confirm or complete this response.]"
            out.append(
                {
                    "no": it["no"],
                    "title": cond.split(".")[0][:60],
                    "condition": cond,
                    "group": "needs_input" if not hits else "quick_fix",
                    "page": "",
                    "response": response,
                }
            )
        return Completion(
            data={
                "opening": "Thank you for the review. Responses to each item are below.",
                "items": out,
                "closing": "[APPRAISER: confirm your conclusion before sending.]",
            },
            input_tokens=len(user) // 4,
            output_tokens=200,
            model="stub",
        )


_stub_singleton: StubDraftClient | None = None
_override: DraftClient | None = None


def set_client(client: DraftClient | None) -> None:
    """Tests and the offline e2e script inject a client here."""
    global _override
    _override = client


def get_client() -> DraftClient:
    global _stub_singleton
    if _override is not None:
        return _override
    if get_settings().ai_backend == "anthropic":
        return AnthropicDraftClient()
    if _stub_singleton is None:
        _stub_singleton = StubDraftClient()
    return _stub_singleton
