from datetime import datetime

from stip.timeutil import CT, cutoff_status, due_for, fmt_ct


def ct(y, m, d, h, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=CT)


def test_before_two_pm_on_a_weekday_is_same_day():
    due, same = due_for(ct(2026, 10, 21, 13, 59))  # Wednesday
    assert same and fmt_ct(due) == "Oct 21, 2026, 5:00 pm CT"


def test_at_two_pm_it_is_next_business_day_noon():
    due, same = due_for(ct(2026, 10, 21, 14, 0))
    assert not same and fmt_ct(due) == "Oct 22, 2026, 12:00 pm CT"


def test_friday_afternoon_and_weekend_go_to_monday_noon():
    assert fmt_ct(due_for(ct(2026, 10, 23, 15, 0))[0]) == "Oct 26, 2026, 12:00 pm CT"
    assert fmt_ct(due_for(ct(2026, 10, 24, 9, 0))[0]) == "Oct 26, 2026, 12:00 pm CT"
    assert fmt_ct(due_for(ct(2026, 10, 25, 23, 0))[0]) == "Oct 26, 2026, 12:00 pm CT"


def test_dst_change_is_handled():
    # US clocks go back on Nov 1, 2026. Friday Oct 30 after cutoff -> Monday Nov 2 noon CST.
    due, _ = due_for(ct(2026, 10, 30, 16, 0))
    assert fmt_ct(due) == "Nov 2, 2026, 12:00 pm CT"
    assert due.utcoffset().total_seconds() == 0 and due.hour == 18  # noon CST = 18:00 UTC


def test_holidays(monkeypatch):
    from stip.config import get_settings

    monkeypatch.setenv("STIP_HOLIDAYS", "2026-11-26")
    get_settings.cache_clear()
    assert fmt_ct(due_for(ct(2026, 11, 25, 15, 0))[0]) == "Nov 27, 2026, 12:00 pm CT"
    assert not due_for(ct(2026, 11, 26, 9, 0))[1]


def test_cutoff_indicator():
    s = cutoff_status(ct(2026, 10, 21, 12, 48))
    assert s.before_cutoff and s.minutes_left == 72
    assert s.label == "Same-day cutoff 2 pm CT today: 1 h 12 min left"
    s = cutoff_status(ct(2026, 10, 21, 15, 0))
    assert not s.before_cutoff and "Thu Oct 22" in s.label
    s = cutoff_status(ct(2026, 10, 24, 10, 0))
    assert not s.business_day and "Mon Oct 26" in s.label
