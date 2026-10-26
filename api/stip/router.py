"""What the shared host mounts: one APIRouter (every route under /stip) plus startup/shutdown hooks.

    import stip
    app.include_router(stip.router)
    # in the host's lifespan:
    stip.startup()        # logging, config check, SQLite tables in dev, optional in-process scheduler
    ...
    stip.shutdown()
    # the host's cron job:
    stip.jobs.run_retention()   # or stip.jobs.run_jobs() for retention + draft retries
"""

from __future__ import annotations

import threading
import time

from fastapi import APIRouter
from sqlalchemy import text

from . import log as logmod
from .config import get_settings
from .db import Base, get_engine, is_sqlite, session_scope
from .log import log
from .routes import admin, agency, app as app_routes, auth, inbound, stats

router = APIRouter()
router.include_router(auth.router)
router.include_router(inbound.router)
router.include_router(app_routes.router)
router.include_router(admin.router)
router.include_router(agency.router)
router.include_router(stats.router)


@router.get("/stip/healthz", tags=["ops"])
def health():
    started = time.monotonic()
    with session_scope() as db:
        db.execute(text("SELECT 1"))
    return {"ok": True, "product": "stip", "db_ms": int((time.monotonic() - started) * 1000)}


_stop = threading.Event()
_thread: threading.Thread | None = None


def _scheduler() -> None:
    import time

    from .jobs import run_jobs, run_review_alerts

    s = get_settings()
    interval = s.job_interval_seconds
    tick = max(10, min(s.review_alert_interval_seconds, interval))
    next_jobs = time.monotonic() + interval
    alert_pause_until = 0.0
    while not _stop.wait(tick):
        now = time.monotonic()
        if now >= alert_pause_until:
            try:
                run_review_alerts()
            except Exception as e:  # noqa: BLE001 - keep the loop alive; back off so a broken mailer isn't hammered
                log("review_alerts.error", level="error", error_kind=type(e).__name__)
                alert_pause_until = now + 600
        if now >= next_jobs:
            next_jobs = now + interval
            try:
                run_jobs()
            except Exception as e:  # noqa: BLE001 - keep the loop alive, log the kind only
                log("jobs.error", level="error", error_kind=type(e).__name__)


def startup() -> None:
    """Call once from the host's lifespan. Raises in production if required settings are missing."""
    global _thread
    s = get_settings()
    logmod.setup(s.log_level)
    problems = s.problems()
    if problems:
        log("config.missing", level="error", settings=problems)
        if s.is_production:
            raise RuntimeError(f"Stip: missing production settings: {', '.join(problems)}")
    if is_sqlite():
        Base.metadata.create_all(get_engine())  # dev and tests; Postgres uses the Alembic migrations
    if s.run_scheduler and _thread is None:
        _stop.clear()
        _thread = threading.Thread(target=_scheduler, name="stip-jobs", daemon=True)
        _thread.start()
    log("stip.started", env=s.app_env, ai=s.ai_backend, email=s.email_backend, scheduler=s.run_scheduler)


def shutdown() -> None:
    global _thread
    _stop.set()
    _thread = None
