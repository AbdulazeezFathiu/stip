"""Structured JSON logs. Call sites pass ids, counts and codes only, never customer text.

`log()` drops any field whose name suggests free text, as a second line of defence.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

_BLOCKED = {"text", "body", "request", "notes", "draft", "subject", "content", "message", "email_body", "original"}

logger = logging.getLogger("stip")


def setup(level: str = "INFO") -> None:
    if getattr(setup, "_done", False):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(level.upper())
    logger.propagate = False
    setup._done = True  # type: ignore[attr-defined]


def log(event: str, level: str = "info", **fields) -> None:
    safe = {k: v for k, v in fields.items() if k not in _BLOCKED}
    record = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "level": level, "event": event, **safe}
    getattr(logger, level if level in ("debug", "info", "warning", "error") else "info")(
        json.dumps(record, default=str)
    )
