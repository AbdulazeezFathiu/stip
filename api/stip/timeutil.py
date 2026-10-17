"""The same-day rule, as the site states it.

"Requests received by 2 pm US Central, Monday to Friday, come back the same day.
 Later ones come back by noon US Central the next business day."

Same-day drafts are due at the end of the business day (SAME_DAY_DUE_HOUR_CT, 5 pm by default).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from .config import get_settings

CT = ZoneInfo("America/Chicago")


def _holidays() -> set[date]:
    out = set()
    for d in get_settings().list_of(get_settings().holidays):
        try:
            out.add(date.fromisoformat(d))
        except ValueError:
            pass
    return out


def is_business_day(d: date) -> bool:
    return d.weekday() < 5 and d not in _holidays()


def next_business_day(d: date) -> date:
    d = d + timedelta(days=1)
    while not is_business_day(d):
        d += timedelta(days=1)
    return d


def _at(d: date, hour: int) -> datetime:
    return datetime.combine(d, time(hour, 0), tzinfo=CT).astimezone(timezone.utc)


def due_for(received: datetime) -> tuple[datetime, bool]:
    """(due_at in UTC, same_day) for a request received at `received`."""
    s = get_settings()
    local = received.astimezone(CT)
    if is_business_day(local.date()) and local.time() < time(s.cutoff_hour_ct, 0):
        return _at(local.date(), s.same_day_due_hour_ct), True
    return _at(next_business_day(local.date()), s.next_day_due_hour_ct), False


@dataclass
class CutoffStatus:
    now_ct: str
    business_day: bool
    before_cutoff: bool
    cutoff_at: datetime | None  # today's cutoff (UTC) if today is a business day
    minutes_left: int | None
    label: str


def cutoff_status(now: datetime | None = None) -> CutoffStatus:
    s = get_settings()
    now = now or datetime.now(timezone.utc)
    local = now.astimezone(CT)
    bday = is_business_day(local.date())
    cutoff = _at(local.date(), s.cutoff_hour_ct) if bday else None
    before = bool(cutoff and now < cutoff)
    hour = _hour_label(s.cutoff_hour_ct)
    if before:
        mins = int((cutoff - now).total_seconds() // 60)
        label = f"Same-day cutoff {hour} CT today: {fmt_minutes(mins)} left"
    else:
        nxt = next_business_day(local.date())
        mins = None
        label = (
            f"Past today's {hour} CT cutoff. New requests are due by noon CT {nxt.strftime('%a %b')} {nxt.day}"
            if bday
            else f"Not a business day. New requests are due by noon CT {nxt.strftime('%a %b')} {nxt.day}"
        )
    return CutoffStatus(
        now_ct=fmt_ct(now),
        business_day=bday,
        before_cutoff=before,
        cutoff_at=cutoff,
        minutes_left=mins,
        label=label,
    )


def _hour_label(h: int) -> str:
    if h == 12:
        return "noon"
    return f"{h % 12 or 12} {'am' if h < 12 else 'pm'}"


def fmt_minutes(mins: int) -> str:
    mins = max(0, int(mins))
    d, rem = divmod(mins, 1440)
    h, m = divmod(rem, 60)
    if d:
        return f"{d} d {h} h"
    if h:
        return f"{h} h {m} min"
    return f"{m} min"


def fmt_ct(dt: datetime | None) -> str:
    """'Oct 21, 2026, 9:12 am CT', the format the email templates use."""
    if dt is None:
        return ""
    local = dt.astimezone(CT)
    hour = local.hour % 12 or 12
    ampm = "am" if local.hour < 12 else "pm"
    return f"{local.strftime('%b')} {local.day}, {local.year}, {hour}:{local.minute:02d} {ampm} CT"


def fmt_date_long(dt: datetime | None) -> str:
    """'October 24, 2026' (US Central date)."""
    if dt is None:
        return ""
    local = dt.astimezone(CT)
    return f"{local.strftime('%B')} {local.day}, {local.year}"


def fmt_date_short(dt: datetime | None) -> str:
    if dt is None:
        return ""
    local = dt.astimezone(CT)
    return f"{local.strftime('%b')} {local.day}, {local.year}"
