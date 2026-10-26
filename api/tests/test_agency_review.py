"""The agency reviewer's API: auth, the queue, approve, edit (guard re-run), escalate, the daily cap, audit events."""

from __future__ import annotations

import copy

import pytest

from stip.ai import client as ai_client
from stip.ai.client import StubDraftClient
from stip.config import get_settings
from stip.models import Event, RevisionRequest

from .conftest import demo_sample, emails_of_kind
from .test_flow import sample4_draft

TOKEN = "agency-test-token-0123456789"
H = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def agency(client, monkeypatch):
    monkeypatch.setenv("STIP_AGENCY_TOKEN", TOKEN)
    get_settings.cache_clear()
    ai_client.set_client(StubDraftClient(fixed=sample4_draft()))
    return client


def _request(client, email="dana@appraisals.example") -> str:
    s4 = demo_sample(4)
    r = client.post("/stip/intake/form", json={"email": email, "request": s4["request"], "notes": s4["notes"],
                                               "redacted": True})
    assert r.status_code == 200, r.text
    return r.json()["ref"]


def test_off_without_token(client):
    assert client.get("/stip/agency/review/queue").status_code == 404


def test_bad_token(agency):
    assert agency.get("/stip/agency/review/queue", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert agency.get("/stip/agency/review/queue").status_code == 401


def test_queue_and_detail_are_redacted(agency):
    ref = _request(agency)
    q = agency.get("/stip/agency/review/queue", headers=H).json()
    assert [i["ref"] for i in q["items"]] == [ref] and q["daily_cap"] == 30 and not q["capped"]
    d = agency.get(f"/stip/agency/review/{ref}", headers=H).json()
    assert d["draft"]["items"] and d["request_redacted"] and not d["escalated"]
    blob = str(d)
    assert "66 Heron Point Dr" not in blob and "SAMPLE-4004" not in blob and "dana@" not in blob
    assert "[subject]" in d["request_redacted"]


def test_approve_sends_and_audits(agency, env, db):
    ref = _request(agency)
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                    json={"decision": "approve", "summary": "Checked 6 items against notes; no value language.",
                          "checks": {"matches_notes": True, "no_value_change": True, "redaction_ok": True}})
    assert r.status_code == 200 and r.json()["ok"], r.text
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "sent"
    assert emails_of_kind(env, "draft")[-1]["To"] == "dana@appraisals.example"
    ev = db.query(Event).filter_by(kind="review.approved", request_id=req.id).one()
    assert "matches_notes=yes" in ev.detail
    assert agency.get("/stip/agency/review/queue", headers=H).json()["items"] == []
    # Twice is refused.
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "approve", "summary": "again"}).status_code == 409


def test_summary_required(agency):
    ref = _request(agency)
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "approve", "summary": " "})
    assert r.status_code == 422


def test_edit_then_send(agency, env, db):
    ref = _request(agency)
    d = agency.get(f"/stip/agency/review/{ref}", headers=H).json()
    draft = copy.deepcopy(d["draft"])
    draft["items"][0]["response"] += " See page 8."
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                    json={"decision": "edit", "summary": "Added page reference from notes.", "draft": draft})
    assert r.json()["ok"], r.text
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "sent" and req.draft_edited["items"][0]["response"].endswith("See page 8.")
    assert db.query(Event).filter_by(kind="review.edited", request_id=req.id).count() == 1


def test_edit_with_value_language_is_refused(agency, env, db):
    ref = _request(agency)
    draft = copy.deepcopy(agency.get(f"/stip/agency/review/{ref}", headers=H).json()["draft"])
    draft["items"][0]["response"] = "The opinion of value has been increased to $512,000 as requested."
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                    json={"decision": "edit", "summary": "try", "draft": draft})
    body = r.json()
    assert body["ok"] is False and body["refused"] == "blocked_by_value_guard"
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "blocked" and not emails_of_kind(env, "draft")


def test_escalate_leaves_it_for_admin(agency, db):
    ref = _request(agency)
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                    json={"decision": "escalate", "summary": "Notes contradict item 3; needs the appraiser's call."})
    assert r.json()["ok"]
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "review"
    assert agency.get("/stip/agency/review/queue", headers=H).json()["items"] == []
    assert db.query(Event).filter_by(kind="review.escalated", request_id=req.id, level="alert").count() == 1
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "approve", "summary": "x"}).status_code == 409


def test_daily_cap(agency, monkeypatch, db):
    monkeypatch.setenv("STIP_AGENCY_REVIEW_DAILY_CAP", "1")
    get_settings.cache_clear()
    a = _request(agency, "a@one.example")
    b = _request(agency, "b@two.example")
    assert agency.post(f"/stip/agency/review/{a}/decision", headers=H,
                       json={"decision": "approve", "summary": "ok"}).json()["ok"]
    q = agency.get("/stip/agency/review/queue", headers=H).json()
    assert q["capped"] and q["items"] == []
    assert agency.post(f"/stip/agency/review/{b}/decision", headers=H,
                       json={"decision": "approve", "summary": "ok"}).status_code == 429
    from stip.routes.agency import pending_counter
    assert pending_counter(db) == (0, 0)


def test_pending_counter(agency, db):
    from stip.routes.agency import pending_counter
    assert pending_counter(db) == (0, 0)
    ref = _request(agency)
    n, latest = pending_counter(db)
    assert n == 1 and latest == db.query(RevisionRequest).filter_by(ref=ref).one().id


def test_alerts_off_with_none(agency, env, db, monkeypatch):
    from stip.review_alerts import send_alerts
    monkeypatch.setenv("STIP_REVIEW_ALERT_TO", "none")
    get_settings.cache_clear()
    _request(agency)
    assert send_alerts(db) == 0 and not emails_of_kind(env, "review_alert")
