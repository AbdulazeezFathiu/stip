"""Tell the reviewer when drafts are waiting in /admin. No AI, no customer text: refs and times only.

- Alert: every request in review (or blocked by the value guard) is announced once. The first one goes out on the
  next tick; anything else that reaches the queue within STIP_REVIEW_ALERT_BATCH_MINUTES of the last alert waits
  and goes out together in one email.
- Reminder: once per business day, STIP_REVIEW_REMINDER_MINUTES before the same-day cutoff (2 pm CT), if anything
  is still waiting.

Runs from the in-process scheduler every STIP_REVIEW_ALERT_INTERVAL_SECONDS. Recipients: STIP_REVIEW_ALERT_TO only (empty or
"none" = no emails; the default). Times are shown in STIP_REVIEW_ALERT_TZ (Africa/Lagos) and in CT.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session

from .config import get_settings
from .log import log
from .mailer import notice, site
from .models import OutboundEmail, RevisionRequest
from .timeutil import CT, cutoff_status, fmt_ct

WAITING = ("review", "blocked")
ALERT_KIND = "review_alert"
REMINDER_KIND = "review_reminder"
FOOTER = "You got this email because this address is listed in STIP_REVIEW_ALERT_TO."


def recipients() -> list[str]:
    """Only addresses listed in STIP_REVIEW_ALERT_TO. Nothing by default, and never the admins as a fallback: since
    26 Oct 2026 the agency's reviewer picks drafts up itself (wake topic stip_review) and Subomi gets no Stip email."""
    s = get_settings()
    if s.review_alert_to.strip().lower() == "none":
        return []
    return s.list_of(s.review_alert_to)


def fmt_local(dt: datetime | None) -> str:
    """'Mon Oct 26, 8:00 pm Lagos'."""
    if dt is None:
        return ""
    tz = ZoneInfo(get_settings().review_alert_tz)
    local = dt.astimezone(tz)
    hour = local.hour % 12 or 12
    label = get_settings().review_alert_tz.rsplit("/", 1)[-1].replace("_", " ")
    return f"{local.strftime('%a %b')} {local.day}, {hour}:{local.minute:02d} {'am' if local.hour < 12 else 'pm'} {label}"


def _waiting(db: Session) -> list[RevisionRequest]:
    return (
        db.query(RevisionRequest)
        .filter(RevisionRequest.status.in_(WAITING))
        .order_by(RevisionRequest.due_at.asc(), RevisionRequest.received_at.asc())
        .all()
    )


def _facts(reqs: list[RevisionRequest]) -> list[tuple[str, str]]:
    out = []
    for r in reqs:
        kind = "same day" if r.same_day else "next day"
        blocked = ", held by the value guard" if r.status == "blocked" else ""
        out.append((r.ref, f"received {fmt_local(r.received_at)}; due {fmt_local(r.due_at)} ({fmt_ct(r.due_at)}, {kind}){blocked}"))
    return out


def _last_sent(db: Session, kind: str) -> datetime | None:
    v = db.query(func.max(OutboundEmail.created_at)).filter(OutboundEmail.kind == kind).scalar()
    if v is not None and v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    return v


def _send(db: Session, kind: str, subject: str, title: str, paragraphs: list[str], reqs: list[RevisionRequest],
          now: datetime) -> int:
    n = 0
    for to in recipients():
        rec = notice(db, to=to, kind=kind, subject=subject, title=title, preheader=paragraphs[0], paragraphs=paragraphs,
               facts=_facts(reqs), button=("Open the review queue", site("/admin")), footer_reason=FOOTER)
        rec.created_at = now  # the clock the once-a-day check reads
        n += 1
    return n


def send_alerts(db: Session, now: datetime | None = None) -> int:
    """Announce requests that reached the queue and have not been announced. Returns emails sent."""
    s = get_settings()
    now = now or datetime.now(timezone.utc)
    if not recipients():
        return 0
    new = [r for r in _waiting(db) if r.review_alerted_at is None]
    if not new:
        return 0
    last = db.query(func.max(RevisionRequest.review_alerted_at)).scalar()
    if last is not None and last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    if last and now - last < timedelta(minutes=s.review_alert_batch_minutes):
        return 0  # batched into the next alert
    refs = ", ".join(r.ref for r in new)
    subject = f"Stip: {len(new)} draft{'s' if len(new) != 1 else ''} to review ({refs})"
    first_due = min(r.due_at for r in new)
    paragraphs = [
        f"Stip has {len(new)} new draft{'s' if len(new) != 1 else ''} waiting for review. "
        f"The earliest is due {fmt_local(first_due)}.",
        "Read, edit if needed, and approve in /admin. A person reads every draft before it goes out.",
    ]
    sent = _send(db, ALERT_KIND, subject, "Drafts to review", paragraphs, new, now)
    for r in new:
        r.review_alerted_at = now
    db.flush()
    log("review.alerted", refs=[r.ref for r in new], emails=sent)
    return sent


def send_reminder(db: Session, now: datetime | None = None) -> int:
    """Once per business day, shortly before the same-day cutoff, if anything is still waiting."""
    s = get_settings()
    now = now or datetime.now(timezone.utc)
    cs = cutoff_status(now)
    if not recipients() or not cs.before_cutoff or cs.cutoff_at is None:
        return 0
    if now < cs.cutoff_at - timedelta(minutes=s.review_reminder_minutes):
        return 0
    last = _last_sent(db, REMINDER_KIND)
    if last and last.astimezone(CT).date() == now.astimezone(CT).date():
        return 0
    waiting = _waiting(db)
    if not waiting:
        return 0
    subject = f"Stip: {len(waiting)} draft{'s' if len(waiting) != 1 else ''} still unreviewed, cutoff {fmt_local(cs.cutoff_at)}"
    paragraphs = [
        f"{len(waiting)} draft{'s are' if len(waiting) != 1 else ' is'} still waiting for review. "
        f"The same-day cutoff is {fmt_local(cs.cutoff_at)} ({fmt_ct(cs.cutoff_at)}), {cs.minutes_left} minutes from now.",
        "Same-day drafts are due by the end of the US Central business day.",
    ]
    sent = _send(db, REMINDER_KIND, subject, "Drafts still waiting", paragraphs, waiting, now)
    log("review.reminded", refs=[r.ref for r in waiting], emails=sent)
    return sent


def run(db: Session, now: datetime | None = None) -> dict:
    return {"alerts": send_alerts(db, now), "reminders": send_reminder(db, now)}
