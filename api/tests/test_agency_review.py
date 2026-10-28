"""The agency reviewer's API: auth, the queue, the server-side review check (the only place draft text is read),
approve, edit (the check's edits, guard re-run), escalate, caps, and that no appraiser text reaches the agency."""

from __future__ import annotations

import pytest

from stip.ai import client as ai_client
from stip.ai.client import DRAFT_SCHEMA, REVIEW_CHECKS, Completion, StubDraftClient
from stip.config import get_settings
from stip.models import AiCall, Event, RevisionRequest

from .conftest import demo_sample, emails_of_kind
from .test_flow import sample4_draft

TOKEN = "agency-test-token-0123456789"
H = {"Authorization": f"Bearer {TOKEN}"}
SECRETS = ("66 Heron Point Dr", "SAMPLE-4004", "dana@")


class Reviewer(StubDraftClient):
    """Drafts with sample 4; the review call returns `verdict` (and `edits`)."""

    def __init__(self, verdict="approve", edits=None):
        super().__init__(fixed=sample4_draft())
        self.verdict, self.edits, self.review_calls, self.review_kwargs = verdict, edits or [], 0, None

    def complete(self, *, system, user, model, schema=None, max_tokens=None, effort=None):
        if schema is None or schema is DRAFT_SCHEMA:
            return super().complete(system=system, user=user, model=model)
        self.review_calls += 1
        self.review_kwargs = {"model": model, "max_tokens": max_tokens, "effort": effort, "user": user}
        return Completion(data={"verdict": self.verdict, "checks": {k: self.verdict == "approve" or k == "redaction_ok" for k in REVIEW_CHECKS},
                                "reasons": ["item 2 states a page the notes don't give"] if self.verdict != "approve" else ["all items checked"],
                                "edits": self.edits, "escalate_reason": "notes contradict item 3" if self.verdict == "escalate" else ""},
                          input_tokens=3000, output_tokens=400, model="claude-sonnet-5-5")


@pytest.fixture
def agency(client, monkeypatch):
    monkeypatch.setenv("STIP_AGENCY_TOKEN", TOKEN)
    get_settings.cache_clear()
    rv = Reviewer()
    ai_client.set_client(rv)
    client.rv = rv
    return client


def _request(client, email="dana@appraisals.example") -> str:
    s4 = demo_sample(4)
    r = client.post("/stip/intake/form", json={"email": email, "request": s4["request"], "notes": s4["notes"],
                                               "redacted": True})
    assert r.status_code == 200, r.text
    return r.json()["ref"]


def _no_text(blob) -> None:
    s = str(blob)
    for secret in SECRETS:
        assert secret not in s
    assert "request_redacted" not in s and "notes_redacted" not in s and "'response'" not in s


def test_off_without_token(client):
    assert client.get("/stip/agency/review/queue").status_code == 404


def test_bad_token(agency):
    assert agency.get("/stip/agency/review/queue", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert agency.get("/stip/agency/review/queue").status_code == 401


def test_queue_and_detail_carry_no_text(agency):
    ref = _request(agency)
    q = agency.get("/stip/agency/review/queue", headers=H).json()
    assert [i["ref"] for i in q["items"]] == [ref] and q["items"][0]["check"] is None
    d = agency.get(f"/stip/agency/review/{ref}", headers=H).json()
    _no_text(q)
    _no_text(d)
    assert "draft" not in d and d["guard"] == {"blocked": False, "rules": []}


def test_check_then_approve(agency, env, db):
    ref = _request(agency)
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "approve", "summary": "x"}).json()["detail"] == "check_first"
    c = agency.post(f"/stip/agency/review/{ref}/check", headers=H).json()
    assert c["ok"] and c["verdict"] == "approve" and all(c["checks"].values()) and c["failed_checks"] == []
    assert "reasons" not in c and "escalate_reason" not in c  # the model's words stay in Stip
    _no_text(c)
    kw = agency.rv.review_kwargs
    assert kw["model"] == "claude-sonnet-5-5" and kw["max_tokens"] == 6000 and kw["effort"] == "low"
    assert "[subject]" in kw["user"] and "66 Heron Point Dr" not in kw["user"]  # redacted text only
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                    json={"decision": "approve", "summary": "Check approved; nothing to change."})
    assert r.json()["ok"], r.text
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "sent" and emails_of_kind(env, "draft")
    ev = db.query(Event).filter_by(kind="review.approved", request_id=req.id).one()
    assert "check=approve" in ev.detail and "matches_notes=yes" in ev.detail
    calls = db.query(AiCall).filter_by(request_id=req.id).all()
    assert sorted(c.prompt_version for c in calls) == ["draft-v1", "review-v2"]


def test_decision_must_match_check(agency, db):
    agency.rv.verdict = "escalate"
    ref = _request(agency)
    c = agency.post(f"/stip/agency/review/{ref}/check", headers=H).json()
    assert c["verdict"] == "escalate" and "matches_notes" in c["failed_checks"] and "reasons" not in c
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.review_check["escalate_reason"] == "notes contradict item 3"  # kept for /admin
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "approve", "summary": "x"})
    assert r.status_code == 409 and r.json()["detail"] == "check_said_escalate"


def test_check_edit_is_applied_server_side(agency, env, db):
    ref = _request(agency)
    draft = db.query(RevisionRequest).filter_by(ref=ref).one().current_draft
    no = draft["items"][0]["no"]
    agency.rv.verdict, agency.rv.edits = "edit", [{"target": no, "text": "[APPRAISER: confirm the page reference.]"}]
    c = agency.post(f"/stip/agency/review/{ref}/check", headers=H).json()
    assert c["verdict"] == "edit" and c["changed"] == [no]
    _no_text(c)
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                    json={"decision": "edit", "summary": "Applied the check's flag on item 1."})
    assert r.json()["ok"], r.text
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "sent" and req.draft_edited["items"][0]["response"] == "[APPRAISER: confirm the page reference.]"
    assert db.query(Event).filter_by(kind="review.edited", request_id=req.id).count() == 1


def test_edit_with_value_language_is_refused(agency, env, db):
    ref = _request(agency)
    no = db.query(RevisionRequest).filter_by(ref=ref).one().current_draft["items"][0]["no"]
    agency.rv.verdict = "edit"
    agency.rv.edits = [{"target": no, "text": "The opinion of value has been increased to $512,000 as requested."}]
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    body = agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "edit", "summary": "try"}).json()
    assert body["ok"] is False and body["refused"] == "blocked_by_value_guard"
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(req)
    assert req.status == "blocked" and not emails_of_kind(env, "draft")


def test_bad_edit_target_fails_the_check(agency, db):
    ref = _request(agency)
    agency.rv.verdict, agency.rv.edits = "edit", [{"target": "99", "text": "x"}]
    r = agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    assert r.status_code == 502 and "review_bad_target" in r.json()["detail"]
    assert db.query(AiCall).filter_by(prompt_version="review-v2", ok=False).count() == 1


def test_stale_check_after_admin_edit(agency, db):
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    d = dict(req.current_draft)
    d["closing"] = "Changed by an admin."
    from stip.pipeline import save_edit
    save_edit(db, req, d)
    db.commit()
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "approve", "summary": "x"})
    assert r.json()["detail"] == "check_first"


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
    assert agency.post(f"/stip/agency/review/{ref}/check", headers=H).status_code == 409


def test_review_caps(agency, monkeypatch):
    monkeypatch.setenv("STIP_AI_REVIEW_DAILY_CAP", "1")
    get_settings.cache_clear()
    a = _request(agency, "a@one.example")
    b = _request(agency, "b@two.example")
    assert agency.post(f"/stip/agency/review/{a}/check", headers=H).status_code == 200
    r = agency.post(f"/stip/agency/review/{b}/check", headers=H)
    assert r.status_code == 429 and r.json()["detail"] == "review_daily_cap"
    assert agency.rv.review_calls == 1


def test_checks_per_request(agency):
    ref = _request(agency)
    for _ in range(4):
        assert agency.post(f"/stip/agency/review/{ref}/check", headers=H).status_code == 200
    r = agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    assert r.status_code == 429 and r.json()["detail"] == "review_checks_used_up"


def test_review_calls_dont_use_the_drafting_cap(agency, monkeypatch, db):
    from stip.ai.drafting import calls_today
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    assert calls_today(db) == 1  # the draft only


def test_daily_decision_cap(agency, monkeypatch, db):
    monkeypatch.setenv("STIP_AGENCY_REVIEW_DAILY_CAP", "1")
    get_settings.cache_clear()
    a = _request(agency, "a@one.example")
    b = _request(agency, "b@two.example")
    agency.post(f"/stip/agency/review/{a}/check", headers=H)
    assert agency.post(f"/stip/agency/review/{a}/decision", headers=H,
                       json={"decision": "approve", "summary": "ok"}).json()["ok"]
    q = agency.get("/stip/agency/review/queue", headers=H).json()
    assert q["capped"] and q["items"] == []
    assert agency.post(f"/stip/agency/review/{b}/decision", headers=H,
                       json={"decision": "escalate", "summary": "ok"}).status_code == 429
    from stip.routes.agency import pending_counter
    assert pending_counter(db) == (0, 0)


def test_retention_clears_review_check(agency, db):
    from stip.retention import REQUEST_FIELDS
    assert "review_check" in REQUEST_FIELDS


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
