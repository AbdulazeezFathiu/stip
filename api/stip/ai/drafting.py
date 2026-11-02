"""One drafting call: build the prompt from redacted text only, call the model, validate, log.

The log line and the AiCall row carry the prompt version, model, tokens and latency, never text.
"""

from __future__ import annotations

import time
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from ..config import get_settings
from ..log import log
from ..models import AiCall, LibraryReply, RevisionRequest, utcnow
from ..redact import redact
from .client import Completion, DraftError, get_client
from datetime import datetime

PROMPTS_DIR = Path(__file__).parent / "prompts"
PROMPT_VERSION = "draft-v1"
NOT_A_REQUEST = "not_a_request"
GROUPS = {"answered", "quick_fix", "needs_input", "independence"}
LIBRARY_EXAMPLES = 3
LIBRARY_CHARS = 1500


@lru_cache
def load_prompt(version: str = PROMPT_VERSION) -> str:
    return (PROMPTS_DIR / f"{version}.md").read_text(encoding="utf-8")


def _block(name: str, body: str) -> str:
    return f"<{name}>\n{body.strip()}\n</{name}>"


def build_user_message(req: RevisionRequest, standing_notes: str, library: list[LibraryReply]) -> str:
    """Only redacted text goes in. Library replies and standing notes are re-redacted here too,
    so nothing that slipped into them reaches the model."""
    past = []
    for lib in library[:LIBRARY_EXAMPLES]:
        body = redact(lib.body).texts[0][:LIBRARY_CHARS]
        past.append(f"--- past reply ---\n{body}")
    standing = redact(standing_notes or "").texts[0]
    return "\n\n".join(
        [
            _block("request", req.request_text or ""),
            _block("notes", req.notes_text or "(none)"),
            _block("standing_notes", standing or "(none)"),
            _block("form_type", req.form_type or "Not sure"),
            _block("past_replies", "\n\n".join(past) or "(none)"),
        ]
    )


def validate(data: dict) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise DraftError("bad_shape")
    if not data["items"]:
        # The model found nothing to answer: the email is not a revision request (a pitch, spam, an empty note).
        # Retrying gets the same answer (ST-1007 and ST-1008 burned 3 calls each as `bad_shape`, then sat in
        # `failed` for days), so this is its own kind and the pipeline closes the request instead of retrying.
        raise DraftError(NOT_A_REQUEST)
    items = []
    for it in data["items"]:
        if not isinstance(it, dict) or not str(it.get("response", "")).strip():
            raise DraftError("bad_shape")
        group = it.get("group") if it.get("group") in GROUPS else "needs_input"
        items.append(
            {
                "no": str(it.get("no", "")).strip() or str(len(items) + 1),
                "title": str(it.get("title", "")).strip(),
                "condition": str(it.get("condition", "")).strip(),
                "group": group,
                "page": str(it.get("page", "") or "").strip(),
                "response": str(it["response"]).strip(),
            }
        )
    return {
        "opening": str(data.get("opening", "") or "").strip(),
        "items": items,
        "closing": str(data.get("closing", "") or "").strip(),
    }


class DailyCapReached(DraftError):
    """The spend guard said no. Not a failure of the request: it waits (queued) for the next UTC day."""


def calls_today(db: Session, account_id: int | None = None, now: datetime | None = None) -> int:
    """Model calls since 00:00 UTC, ok or not (a failed call can still cost tokens)."""
    start = (now or utcnow()).replace(hour=0, minute=0, second=0, microsecond=0)
    # drafting calls only: the review check has its own cap (stip/ai/review.py, STIP_AI_REVIEW_DAILY_CAP)
    q = db.query(AiCall).filter(AiCall.created_at >= start, ~AiCall.prompt_version.like("review-%"))
    if account_id is not None:
        q = q.join(RevisionRequest, AiCall.request_id == RevisionRequest.id).filter(
            RevisionRequest.account_id == account_id)
    return q.count()


def check_daily_cap(db: Session, req: RevisionRequest, now: datetime | None = None) -> None:
    """Raise DailyCapReached before a model call that would pass STIP_AI_DAILY_CAP_GLOBAL or
    STIP_AI_DAILY_CAP_PER_ACCOUNT. A cap of 0 stops all drafting."""
    s = get_settings()
    if calls_today(db, now=now) >= s.ai_daily_cap_global:
        raise DailyCapReached("daily_cap_global")
    if calls_today(db, account_id=req.account_id, now=now) >= s.ai_daily_cap_per_account:
        raise DailyCapReached("daily_cap_account")


def run_draft(db: Session, req: RevisionRequest) -> dict:
    s = get_settings()
    library = (
        db.query(LibraryReply)
        .filter(LibraryReply.account_id == req.account_id)
        .order_by(LibraryReply.created_at.desc())
        .limit(LIBRARY_EXAMPLES)
        .all()
    )
    system = load_prompt(PROMPT_VERSION)
    user = build_user_message(req, req.account.standing_notes, library)
    started = time.monotonic()
    call = AiCall(request_id=req.id, model=s.draft_model, prompt_version=PROMPT_VERSION)
    try:
        result: Completion = get_client().complete(system=system, user=user, model=s.draft_model)
        draft = validate(result.data)
    except DraftError as e:
        call.ok = False
        call.error_kind = e.kind
        call.latency_ms = int((time.monotonic() - started) * 1000)
        db.add(call)
        db.flush()
        log("ai.draft", level="warning", ref=req.ref, prompt_version=PROMPT_VERSION, model=s.draft_model,
            ok=False, error_kind=e.kind, latency_ms=call.latency_ms)
        raise
    except Exception as e:  # unexpected: still logged without text
        call.ok = False
        call.error_kind = type(e).__name__[:64]
        call.latency_ms = int((time.monotonic() - started) * 1000)
        db.add(call)
        db.flush()
        log("ai.draft", level="error", ref=req.ref, prompt_version=PROMPT_VERSION, model=s.draft_model,
            ok=False, error_kind=call.error_kind, latency_ms=call.latency_ms)
        raise DraftError(call.error_kind) from e
    call.latency_ms = int((time.monotonic() - started) * 1000)
    call.input_tokens = result.input_tokens
    call.output_tokens = result.output_tokens
    call.model = result.model
    db.add(call)
    db.flush()
    log("ai.draft", ref=req.ref, prompt_version=PROMPT_VERSION, model=result.model, ok=True,
        input_tokens=result.input_tokens, output_tokens=result.output_tokens, latency_ms=call.latency_ms,
        items=len(draft["items"]))
    return draft
