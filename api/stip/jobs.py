"""Background jobs, as plain callables for the shared host's cron job.

    stip.jobs.run_retention()   # the 7-day deletion; returns {"requests": n, "inbound": n}
    stip.jobs.run_jobs()        # retention, then retries of failed drafts

Or from a shell: `python -m stip.jobs [retention|retry|alerts|all]`, or inside the web process with
STIP_RUN_SCHEDULER=1. Run it at least every 15 minutes (STIP_JOB_INTERVAL_SECONDS): deletions are
due one hour before the 7-day mark, so a 15-minute schedule always deletes inside 7 days.
"""

from __future__ import annotations

import sys

from . import log as logmod
from .config import get_settings
from .db import session_scope
from .log import log
from .pipeline import retry_failed
from .retention import run_retention as _run_retention


def run_retention() -> dict:
    """Delete request text whose 7 days are up. Safe to call as often as you like."""
    logmod.setup(get_settings().log_level)
    with session_scope() as db:
        return _run_retention(db)


def run_review_alerts() -> dict:
    """Email the reviewer about drafts waiting in /admin (stip/review_alerts.py, no AI calls), then the hands-off
    fallback (stip/review_fallback.py: Stip's own check, 75 minutes before a draft is due)."""
    from .review_alerts import run
    from .review_fallback import run as run_fallback

    with session_scope() as db:
        out = run(db)
    with session_scope() as db:
        out["fallback"] = run_fallback(db)
    return out


def run_jobs() -> dict:
    with session_scope() as db:
        deleted = _run_retention(db)
    with session_scope() as db:
        retried = retry_failed(db)
    out = {"deleted": deleted, "retried": retried}
    log("jobs.run", **{"deleted_requests": deleted["requests"], "deleted_inbound": deleted["inbound"], "retried": retried})
    return out


def main(argv: list[str]) -> int:
    logmod.setup(get_settings().log_level)
    which = argv[1] if len(argv) > 1 else "all"
    if which == "retention":
        run_retention()
    elif which == "alerts":
        run_review_alerts()
    elif which == "retry":
        with session_scope() as db:
            retry_failed(db)
    else:
        run_jobs()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
