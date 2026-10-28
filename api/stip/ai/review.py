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

REVIEW_VERSION = "review-v2"
REVISE_VERSION = "revise-v1"
# Checks whose failure a fresh draft can fix (the reviser gets the check's reasons). redaction_ok is never fixable.
FIXABLE_CHECKS = {"matches_request", "matches_notes", "no_value_change", "no_invented_facts", "flags_where_needed",
                  "plain_wording"}
ESCALATE_KINDS = ("fixable", "not_a_request", "unsafe")


class ReviewRefused(Exception):
    def __init__(self, code: str, status: int = 409):
        super().__init__(code)
        self.code, self.status = code, status


def draft_hash(draft: dict | None) -> str:
    return hashlib.sha256(json.dumps(draft or {}, sort_keys=True).encode()).hexdigest()[:16]


def review_calls_today(db: Session, now: datetime | None = None, request_id: int | None = None) -> int:
    start = (now or utcnow()).replace(hour=0, minute=0, second=0, microsecond=0)
    q = db.query(AiCall).filter(AiCall.prompt_version.like("review-%"))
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
        "escalate_kind": "",
        "changed": changed,
        "draft_hash": draft_hash(judged),
        "edited_draft": edited,
        "model": res.model, "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
        "checked_at": now.isoformat(),
    }
    check["escalate_kind"] = classify(check, data.get("escalate_kind"))
    req.review_check = check
    db.flush()
    log("ai.review", ref=req.ref, ok=True, verdict=verdict, model=res.model, input_tokens=res.input_tokens,
        output_tokens=res.output_tokens, latency_ms=call.latency_ms, changed=len(changed))
    return check


def classify(check: dict, said: str | None = None) -> str:
    """What a failing check needs: "" (nothing: approve or edit with every check passing), "fixable" (a fresh draft
    from the same request and notes can pass: back to the reviser), "not_a_request" or "unsafe" (a person).
    The code decides the hard lines: a redaction failure is always unsafe, whatever the model said."""
    failed = {k for k, v in (check.get("checks") or {}).items() if not v}
    if "redaction_ok" in failed:
        return "unsafe"
    if check.get("verdict") == "edit" and not failed:
        return ""
    if check.get("verdict") == "approve" and not failed:
        return ""
    said = (said or check.get("escalate_kind") or "").strip()
    if said in ("not_a_request", "unsafe"):
        return said
    if check.get("verdict") == "edit":
        return ""  # an edit claims to fix what it found; the guard and the next check decide
    if failed and not failed <= FIXABLE_CHECKS:
        return "unsafe"
    if not failed and said != "fixable":
        return "not_a_request"  # escalated with every check passing: nothing to fix in the draft itself
    return "fixable"


def kind_of(check: dict | None) -> str:
    """The check's escalate_kind; derived for checks stored before review-v2 (they have no such key)."""
    if not check:
        return ""
    return check["escalate_kind"] if "escalate_kind" in check else classify(check)


def revisions_used(db: Session, req: RevisionRequest) -> int:
    return db.query(AiCall).filter(AiCall.request_id == req.id, AiCall.prompt_version == REVISE_VERSION).count()


def run_revise(db: Session, req: RevisionRequest, now: datetime | None = None) -> dict:
    """One redraft on Stip's own key: the drafting rules plus the last check's reasons and the previous draft. The
    new draft replaces the current one (save_edit: the value guard runs). Counts against the drafting caps and
    STIP_REVIEW_REVISIONS_PER_REQUEST. Returns the new draft."""
    from ..pipeline import PipelineError, save_edit
    from .drafting import PROMPT_VERSION, check_daily_cap

    s = get_settings()
    now = now or utcnow()
    check = req.review_check or {}
    if req.status not in ("review", "blocked") or not req.current_draft:
        raise ReviewRefused("not_in_review")
    kind = kind_of(check)
    if kind in ("unsafe", "not_a_request"):
        raise ReviewRefused("not_fixable")
    if req.status != "blocked":  # a guard block is always worth one redraft; anything else needs a fixable check
        if not check or check.get("draft_hash") != draft_hash(req.current_draft):
            raise ReviewRefused("check_first")
        if kind != "fixable":
            raise ReviewRefused("not_fixable")
    if revisions_used(db, req) >= s.review_revisions_per_request:
        raise ReviewRefused("revisions_used_up", 429)
    try:
        check_daily_cap(db, req, now)
    except DraftError as e:
        raise ReviewRefused(e.kind, 429) from e
    findings = list(check.get("reasons") or [])
    if req.status == "blocked":
        findings.append("The value guard blocked the previous draft: it must not state, defend or support any value.")
    user = "\n\n".join([
        _block("request", req.request_text or ""),
        _block("notes", req.notes_text or "(none)"),
        _block("standing_notes", "(none)"),
        _block("form_type", req.form_type or "Not sure"),
        _block("past_replies", "(none)"),
        _block("previous_draft", json.dumps(req.current_draft or {}, indent=1)),
        _block("review_findings", "\n".join(f"- {f}" for f in findings) or "- the review step escalated it"),
    ])
    system = load_prompt(PROMPT_VERSION) + "\n\n" + load_prompt(REVISE_VERSION)
    started = time.monotonic()
    call = AiCall(request_id=req.id, model=s.draft_model, prompt_version=REVISE_VERSION)
    try:
        res = get_client().complete(system=system, user=user, model=s.draft_model)
        draft = validate(res.data)
    except DraftError as e:
        call.ok, call.error_kind = False, e.kind
        call.latency_ms = int((time.monotonic() - started) * 1000)
        db.add(call)
        db.flush()
        log("ai.revise", level="warning", ref=req.ref, ok=False, error_kind=e.kind)
        raise
    call.latency_ms = int((time.monotonic() - started) * 1000)
    call.input_tokens, call.output_tokens, call.model = res.input_tokens, res.output_tokens, res.model
    db.add(call)
    db.flush()
    try:
        save_edit(db, req, draft)
    except PipelineError as e:
        raise ReviewRefused(e.code, e.status) from e
    prior = dict(req.review_check or {})
    req.review_check = {**prior, "draft_hash": "revised", "revised_from": prior.get("draft_hash")}  # a new check is due
    db.flush()
    log("ai.revise", ref=req.ref, ok=True, model=res.model, input_tokens=res.input_tokens,
        output_tokens=res.output_tokens, latency_ms=call.latency_ms, items=len(draft["items"]),
        blocked=req.status == "blocked")
    return draft


def public_view(check: dict | None) -> dict | None:
    """What the agency may see: the verdict, the per-check booleans, which fields an edit replaces and the usage.
    Never the reasons or the escalate reason (the model can quote the text in them despite the prompt); those stay
    here and show in /admin."""
    if not check:
        return None
    return {k: check[k] for k in ("verdict", "checks", "changed", "model", "input_tokens", "output_tokens",
                                  "checked_at")} | {"failed_checks": [k for k, v in check["checks"].items() if not v],
                                                    "escalate_kind": kind_of(check)}
