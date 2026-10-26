"""The review check: one model call, on Stip's own key, that reads a redacted draft against the redacted request and
notes and returns a verdict (approve, edit with replaced fields, or escalate) with per-check findings.

Called from the agency API (/stip/agency/review/{ref}/check). The agency sees only the verdict, the per-check booleans and
which fields an edit replaces; the text, the reasons and the escalate reason stay here (and show in /admin). The result is stored on the request
(review_check) with a hash of the draft it judged, so a decision can only apply the verdict to that same draft.
Spend: its own daily cap (STIP_AI_REVIEW_DAILY_CAP) and at most STIP_REVIEW_CHECKS_PER_REQUEST checks per draft;
every call is an AiCall row (tokens, model, prompt version review-v1), never text.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime

from sqlalchemy.orm import Session

from ..config import get_settings
from ..log import log
from ..models import AiCall, RevisionRequest, utcnow
from .client import REVIEW_CHECKS, REVIEW_SCHEMA, DraftError, get_client
from .drafting import _block, load_prompt, validate

REVIEW_VERSION = "review-v1"


class ReviewRefused(Exception):
    def __init__(self, code: str, status: int = 409):
        super().__init__(code)
        self.code, self.status = code, status


def draft_hash(draft: dict | None) -> str:
    return hashlib.sha256(json.dumps(draft or {}, sort_keys=True).encode()).hexdigest()[:16]


def review_calls_today(db: Session, now: datetime | None = None, request_id: int | None = None) -> int:
    start = (now or utcnow()).replace(hour=0, minute=0, second=0, microsecond=0)
    q = db.query(AiCall).filter(AiCall.prompt_version == REVIEW_VERSION)
    if request_id is not None:
        return q.filter(AiCall.request_id == request_id).count()
    return q.filter(AiCall.created_at >= start).count()


def build_user_message(req: RevisionRequest) -> str:
    return "\n\n".join([
        _block("request", req.request_text or ""),
        _block("notes", req.notes_text or "(none)"),
        _block("form_type", req.form_type or "Not sure"),
        _block("draft", json.dumps(req.current_draft or {}, indent=1)),
    ])


def apply_edits(draft: dict, edits: list[dict]) -> tuple[dict, list[str]]:
    """Replace whole fields: "opening", "closing" or an item's number (its response). Unknown targets are an error."""
    out = json.loads(json.dumps(draft))
    by_no = {str(it["no"]).strip().lower(): it for it in out["items"]}
    changed = []
    for e in edits:
        target, text = str(e.get("target", "")).strip(), str(e.get("text", "")).strip()
        if not text:
            raise DraftError("review_empty_edit")
        key = target.lower().removeprefix("item ").strip()
        if key in ("opening", "closing"):
            out[key] = text
        elif key in by_no:
            by_no[key]["response"] = text
        else:
            raise DraftError("review_bad_target")
        changed.append(target)
    return validate(out), changed


def run_check(db: Session, req: RevisionRequest, now: datetime | None = None) -> dict:
    """One review call. Returns the stored check (with the edited draft when the verdict is edit)."""
    s = get_settings()
    now = now or utcnow()
    if req.status not in ("review", "blocked") or not req.current_draft:
        raise ReviewRefused("not_in_review")
    if review_calls_today(db, now) >= s.ai_review_daily_cap:
        raise ReviewRefused("review_daily_cap", 429)
    if review_calls_today(db, request_id=req.id) >= s.review_checks_per_request:
        raise ReviewRefused("review_checks_used_up", 429)
    judged = req.current_draft
    started = time.monotonic()
    call = AiCall(request_id=req.id, model=s.review_model, prompt_version=REVIEW_VERSION)
    try:
        res = get_client().complete(system=load_prompt(REVIEW_VERSION), user=build_user_message(req),
                                    model=s.review_model, schema=REVIEW_SCHEMA, max_tokens=s.review_max_tokens,
                                    effort=s.review_effort)
        data = res.data
        verdict = data.get("verdict")
        if verdict not in ("approve", "edit", "escalate"):
            raise DraftError("review_bad_verdict")
        edited, changed = (None, [])
        if verdict == "edit":
            if not data.get("edits"):
                raise DraftError("review_edit_without_edits")
            edited, changed = apply_edits(judged, data["edits"])
    except DraftError as e:
        call.ok, call.error_kind = False, e.kind
        call.latency_ms = int((time.monotonic() - started) * 1000)
        db.add(call)
        db.flush()
        log("ai.review", level="warning", ref=req.ref, ok=False, error_kind=e.kind, latency_ms=call.latency_ms)
        raise
    call.latency_ms = int((time.monotonic() - started) * 1000)
    call.input_tokens, call.output_tokens, call.model = res.input_tokens, res.output_tokens, res.model
    db.add(call)
    check = {
        "verdict": verdict,
        "checks": {k: bool((data.get("checks") or {}).get(k)) for k in REVIEW_CHECKS},
        "reasons": [str(r)[:300] for r in (data.get("reasons") or [])][:12],
        "escalate_reason": str(data.get("escalate_reason") or "")[:300],
        "changed": changed,
        "draft_hash": draft_hash(judged),
        "edited_draft": edited,
        "model": res.model, "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
        "checked_at": now.isoformat(),
    }
    req.review_check = check
    db.flush()
    log("ai.review", ref=req.ref, ok=True, verdict=verdict, model=res.model, input_tokens=res.input_tokens,
        output_tokens=res.output_tokens, latency_ms=call.latency_ms, changed=len(changed))
    return check


def public_view(check: dict | None) -> dict | None:
    """What the agency may see: the verdict, the per-check booleans, which fields an edit replaces and the usage.
    Never the reasons or the escalate reason (the model can quote the text in them despite the prompt); those stay
    here and show in /admin."""
    if not check:
        return None
    return {k: check[k] for k in ("verdict", "checks", "changed", "model", "input_tokens", "output_tokens",
                                  "checked_at")} | {"failed_checks": [k for k, v in check["checks"].items() if not v]}
