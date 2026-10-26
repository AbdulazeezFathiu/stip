"""Reviewer alerts: one email per new draft in the queue, batched within 10 minutes, a reminder before cutoff."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from stip import accounts
from stip.models import RevisionRequest
from stip.review_alerts import fmt_local, run, send_alerts, send_reminder

import pytest

from .conftest import emails_of_kind, text_of

# Monday 26 Oct 2026. CDT is UTC-5, so the 2 pm CT cutoff is 19:00Z (20:00 Lagos).
T0 = datetime(2026, 10, 26, 14, 0, tzinfo=timezone.utc)


def _req(db, ref: str, *, status: str = "review", at: datetime = T0, email: str = "dana@appraisals.example") -> RevisionRequest:
    user, _ = accounts.get_or_create(db, email)
    r = RevisionRequest(ref=ref, account_id=user.account.id, source="form", deliver_to=email, received_at=at,
                        due_at=at.replace(hour=22), same_day=True, status=status, request_text="secret text")
    db.add(r)
    db.commit()
    return r


def test_lagos_format():
    assert fmt_local(T0.replace(hour=19)) == "Mon Oct 26, 8:00 pm Lagos"


@pytest.fixture
def alert_to(monkeypatch):
    from stip.config import get_settings
    monkeypatch.setenv("STIP_REVIEW_ALERT_TO", "reviewer@agency.example")
    get_settings.cache_clear()


def test_no_recipients_by_default_admins_never_emailed(client, env, db):
    _req(db, "ST-1001")
    assert send_alerts(db, T0) == 0 and send_reminder(db, T0.replace(hour=17, minute=45)) == 0
    assert not emails_of_kind(env, "review_alert") and not emails_of_kind(env, "review_reminder")


def test_one_alert_per_request(client, env, db, alert_to):
    r = _req(db, "ST-1001")
    assert send_alerts(db, T0) == 1
    db.commit()
    (msg,) = emails_of_kind(env, "review_alert")
    assert msg["To"] == "reviewer@agency.example" and "ST-1001" in msg["Subject"] and msg["Subject"].startswith("Stip:")
    body = text_of(msg)
    assert "Lagos" in body and "CT" in body and "https://stiphq.com/admin" in body
    assert "secret text" not in body  # refs and times only
    assert r.review_alerted_at is not None
    # Never announced twice.
    assert send_alerts(db, T0 + timedelta(hours=1)) == 0


def test_batches_within_ten_minutes(client, env, db, alert_to):
    _req(db, "ST-1001")
    send_alerts(db, T0)
    db.commit()
    _req(db, "ST-1002", at=T0 + timedelta(minutes=3))
    _req(db, "ST-1003", status="blocked", at=T0 + timedelta(minutes=6))
    assert send_alerts(db, T0 + timedelta(minutes=4)) == 0
    assert send_alerts(db, T0 + timedelta(minutes=9)) == 0
    assert send_alerts(db, T0 + timedelta(minutes=10)) == 1
    db.commit()
    msgs = emails_of_kind(env, "review_alert")
    assert len(msgs) == 2
    assert "2 drafts" in msgs[1]["Subject"] and "ST-1002" in msgs[1]["Subject"] and "ST-1003" in msgs[1]["Subject"]
    assert "value guard" in text_of(msgs[1])


def test_ignores_other_statuses(client, env, db, alert_to):
    for i, st in enumerate(("queued", "drafting", "failed", "sent", "rejected")):
        _req(db, f"ST-10{i}0", status=st)
    assert send_alerts(db, T0) == 0


def test_alert_to_override(client, env, db, monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("STIP_REVIEW_ALERT_TO", "a@x.example, b@x.example")
    get_settings.cache_clear()
    _req(db, "ST-1001")
    assert send_alerts(db, T0) == 2
    db.commit()
    assert sorted(m["To"] for m in emails_of_kind(env, "review_alert")) == ["a@x.example", "b@x.example"]


def test_reminder_window_once_a_day(client, env, db, alert_to):
    _req(db, "ST-1001")
    window = T0.replace(hour=17, minute=30)  # 90 minutes before 19:00Z
    assert send_reminder(db, window - timedelta(minutes=1)) == 0
    assert send_reminder(db, window) == 1
    db.commit()
    assert send_reminder(db, window + timedelta(minutes=30)) == 0  # once a day
    (msg,) = emails_of_kind(env, "review_reminder")
    assert "still unreviewed" in msg["Subject"] and "8:00 pm Lagos" in msg["Subject"]
    # After the cutoff, no reminder.
    assert send_reminder(db, T0.replace(hour=19, minute=1) + timedelta(days=1)) == 0


def test_reminder_needs_waiting_and_business_day(client, env, db, alert_to):
    assert send_reminder(db, T0.replace(hour=18)) == 0  # nothing waiting
    _req(db, "ST-1001")
    saturday = datetime(2026, 10, 31, 18, 0, tzinfo=timezone.utc)
    assert send_reminder(db, saturday) == 0


def test_reminder_after_dst_ends(client, env, db, alert_to):
    # Mon 2 Nov 2026: CST is UTC-6, so the cutoff is 20:00Z = 9:00 pm Lagos; reminder from 18:30Z.
    _req(db, "ST-1001", at=datetime(2026, 11, 2, 14, 0, tzinfo=timezone.utc))
    assert send_reminder(db, datetime(2026, 11, 2, 18, 29, tzinfo=timezone.utc)) == 0
    assert send_reminder(db, datetime(2026, 11, 2, 18, 30, tzinfo=timezone.utc)) == 1
    db.commit()
    assert "9:00 pm Lagos" in emails_of_kind(env, "review_reminder")[0]["Subject"]


def test_run_combines(client, env, db, alert_to):
    _req(db, "ST-1001")
    assert run(db, T0.replace(hour=17, minute=45)) == {"alerts": 1, "reminders": 1}
