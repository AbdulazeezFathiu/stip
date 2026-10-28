"""The hands-off fallback: 75 minutes before a draft is due with no decision, Stip checks it itself and applies an
approve or edit verdict, or holds it (delayed email, escalation listed for the seller)."""

from __future__ import annotations

from datetime import timedelta

from stip.config import get_settings
from stip.models import AiCall, Event, RevisionRequest
from stip.review_fallback import run

from .conftest import emails_of_kind
from .test_agency_review import H, _request, agency  # noqa: F401 - the fixture


def _due(db, ref):
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    return req


def test_nothing_before_the_window(agency, db, env):  # noqa: F811
    ref = _request(agency)
    req = _due(db, ref)
    assert run(db, req.due_at - timedelta(minutes=76)) == {"approved": 0, "edited": 0, "held": 0}
    assert agency.rv.review_calls == 0 and _due(db, ref).status == "review"


def test_approves_inside_the_window(agency, db, env):  # noqa: F811
    ref = _request(agency)
    req = _due(db, ref)
    assert run(db, req.due_at - timedelta(minutes=75)) == {"approved": 1, "edited": 0, "held": 0}
    req = _due(db, ref)
    assert req.status == "sent" and emails_of_kind(env, "draft")
    ev = db.query(Event).filter_by(kind="review.approved", request_id=req.id).one()
    assert ev.detail.startswith("fallback:")
    assert db.query(AiCall).filter_by(request_id=req.id, prompt_version="review-v2").count() == 1


def test_reuses_a_current_check(agency, db, env):  # noqa: F811
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    req = _due(db, ref)
    run(db, req.due_at - timedelta(minutes=30))
    assert agency.rv.review_calls == 1 and _due(db, ref).status == "sent"


def test_applies_edit_with_guard(agency, db, env):  # noqa: F811
    ref = _request(agency)
    no = _due(db, ref).current_draft["items"][0]["no"]
    agency.rv.verdict, agency.rv.edits = "edit", [{"target": no, "text": "[APPRAISER: confirm this item.]"}]
    req = _due(db, ref)
    assert run(db, req.due_at - timedelta(minutes=10))["edited"] == 1
    req = _due(db, ref)
    assert req.status == "sent" and req.draft_edited["items"][0]["response"] == "[APPRAISER: confirm this item.]"


def test_guard_refusal_holds(agency, db, env):  # noqa: F811
    ref = _request(agency)
    no = _due(db, ref).current_draft["items"][0]["no"]
    agency.rv.verdict = "edit"
    agency.rv.edits = [{"target": no, "text": "The opinion of value has been increased to $512,000 as requested."}]
    req = _due(db, ref)
    assert run(db, req.due_at - timedelta(minutes=10))["held"] == 1
    assert _due(db, ref).status == "blocked" and not emails_of_kind(env, "draft")
    assert len(emails_of_kind(env, "delayed")) == 1


def test_escalate_holds_emails_once_and_lists(agency, db, env):  # noqa: F811
    agency.rv.verdict = "escalate"
    ref = _request(agency)
    req = _due(db, ref)
    assert run(db, req.due_at - timedelta(minutes=60))["held"] == 1
    req = _due(db, ref)
    assert req.status == "review" and not emails_of_kind(env, "draft")
    (delayed,) = emails_of_kind(env, "delayed")
    assert ref in delayed["Subject"]
    ev = db.query(Event).filter_by(kind="review.escalated", request_id=req.id).one()
    assert ev.detail.startswith("fallback:") and ev.level == "alert"
    # Held drafts leave the queue: no second check, no second email.
    assert run(db, req.due_at - timedelta(minutes=5)) == {"approved": 0, "edited": 0, "held": 0}
    # The failures were ordinary (fixable): two fresh drafts and checks first, then the hold.
    assert len(emails_of_kind(env, "delayed")) == 1 and agency.rv.review_calls == 3
    items = agency.get("/stip/agency/review/escalations", headers=H).json()["items"]
    assert [(i["ref"], i["source"]) for i in items] == [(ref, "fallback")]
    assert "Heron" not in str(items) and "dana@" not in str(items)


def test_cap_reached_holds(agency, db, env, monkeypatch):  # noqa: F811
    monkeypatch.setenv("STIP_AI_REVIEW_DAILY_CAP", "0")
    get_settings.cache_clear()
    ref = _request(agency)
    req = _due(db, ref)
    assert run(db, req.due_at - timedelta(minutes=10))["held"] == 1
    assert agency.rv.review_calls == 0
    assert "review_daily_cap" in db.query(Event).filter_by(kind="review.escalated").one().detail


def test_off_with_zero(agency, db, monkeypatch):  # noqa: F811
    monkeypatch.setenv("STIP_REVIEW_FALLBACK_MINUTES", "0")
    get_settings.cache_clear()
    ref = _request(agency)
    assert run(db, _due(db, ref).due_at) == {"approved": 0, "edited": 0, "held": 0}
