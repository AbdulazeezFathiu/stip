"""The review policy (stip/review_policy.py): ordinary check failures go back for a fresh draft and a new check;
only unsafe drafts, or ones still failing after the allowed revisions, reach a person; inputs that aren't revision
requests are closed with a short note. Late drafts carry a one-line apology."""

from __future__ import annotations

from datetime import timedelta

from stip.ai.client import DRAFT_SCHEMA, REVIEW_CHECKS, Completion
from stip.models import Account, AiCall, Event, RevisionRequest

from .conftest import emails_of_kind, html_of
from .test_agency_review import H, Reviewer, _request, agency  # noqa: F401 - the fixture
from .test_review_fallback import run


class Scripted(Reviewer):
    """Review calls return the scripted results in order (the last one repeats): (verdict, kind, failed checks)."""

    def __init__(self, script):
        super().__init__()
        self.script, self.revise_calls, self.revise_user = list(script), 0, None

    def complete(self, *, system, user, model, schema=None, max_tokens=None, effort=None):
        if schema is None or schema is DRAFT_SCHEMA:
            if "<review_findings>" in user:
                self.revise_calls += 1
                self.revise_user = user
            return super().complete(system=system, user=user, model=model)
        self.review_calls += 1
        verdict, kind, failed = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        return Completion(data={"verdict": verdict, "checks": {k: k not in failed for k in REVIEW_CHECKS},
                                "reasons": [f"item 1 fails {f}" for f in failed] or ["all items checked"],
                                "edits": [], "escalate_reason": "x" if verdict == "escalate" else "",
                                "escalate_kind": kind},
                          input_tokens=1000, output_tokens=100, model="claude-sonnet-5-5")


def _script(agency, *steps):  # noqa: F811
    from stip.ai import client as ai_client
    rv = Scripted(steps)
    ai_client.set_client(rv)
    agency.rv = rv
    return rv


def _req(db, ref):
    r = db.query(RevisionRequest).filter_by(ref=ref).one()
    db.refresh(r)
    return r


FIXABLE = ("escalate", "fixable", ["matches_request", "plain_wording"])
OK = ("approve", "", [])


def test_agency_escalate_of_a_fixable_draft_is_refused_then_revise_and_send(agency, db, env):  # noqa: F811
    _script(agency, FIXABLE, OK)
    ref = _request(agency)
    c = agency.post(f"/stip/agency/review/{ref}/check", headers=H).json()
    assert c["verdict"] == "escalate" and c["escalate_kind"] == "fixable"
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "escalate", "summary": "x"})
    assert r.status_code == 409 and r.json()["detail"] == "revise_first"
    r = agency.post(f"/stip/agency/review/{ref}/revise", headers=H)
    assert r.status_code == 200 and r.json()["next_step"] == "check"
    assert "item 1 fails matches_request" in agency.rv.revise_user and "<previous_draft>" in agency.rv.revise_user
    assert "[subject]" in agency.rv.revise_user  # redacted text only
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "approve", "summary": "x"}).json()["detail"] == "check_first"
    c = agency.post(f"/stip/agency/review/{ref}/check", headers=H).json()
    assert c["verdict"] == "approve"
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "approve", "summary": "Revised once; check approved."}).json()["ok"]
    assert _req(db, ref).status == "sent" and emails_of_kind(env, "draft") and not emails_of_kind(env, "delayed")
    assert db.query(AiCall).filter_by(prompt_version="revise-v1").count() == 1


def test_resolve_runs_the_whole_loop(agency, db, env):  # noqa: F811
    _script(agency, FIXABLE, FIXABLE, OK)
    ref = _request(agency)
    r = agency.post(f"/stip/agency/review/{ref}/resolve", headers=H).json()
    assert r["outcome"] == "approved" and r["revisions_used"] == 2 and r["status"] == "sent"
    assert db.query(Event).filter_by(kind="review.revised").count() == 2


def test_fallback_revises_then_sends(agency, db, env):  # noqa: F811
    _script(agency, FIXABLE, OK)
    ref = _request(agency)
    req = _req(db, ref)
    assert run(db, req.due_at - timedelta(minutes=30))["approved"] == 1
    assert _req(db, ref).status == "sent" and agency.rv.revise_calls == 1 and not emails_of_kind(env, "delayed")


def test_fixes_used_up_reach_a_person_once(agency, db, env):  # noqa: F811
    _script(agency, FIXABLE)
    ref = _request(agency)
    req = _req(db, ref)
    assert run(db, req.due_at - timedelta(minutes=30))["held"] == 1
    req = _req(db, ref)
    assert req.status == "review" and agency.rv.revise_calls == 2 and agency.rv.review_calls == 3
    assert len(emails_of_kind(env, "delayed")) == 1 and not emails_of_kind(env, "draft")
    items = agency.get("/stip/agency/review/escalations", headers=H).json()["items"]
    assert [(i["ref"], i["kind"]) for i in items] == [(ref, "fixable")]
    # Held: no more work on it, no second email.
    assert run(db, req.due_at - timedelta(minutes=5)) == {"approved": 0, "edited": 0, "held": 0}
    assert len(emails_of_kind(env, "delayed")) == 1


def test_redaction_failure_is_unsafe_whatever_the_model_says(agency, db, env):  # noqa: F811
    _script(agency, ("escalate", "fixable", ["redaction_ok"]))
    ref = _request(agency)
    c = agency.post(f"/stip/agency/review/{ref}/check", headers=H).json()
    assert c["escalate_kind"] == "unsafe"
    assert agency.post(f"/stip/agency/review/{ref}/revise", headers=H).json()["detail"] == "not_fixable"
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "escalate", "summary": "redaction"})
    assert r.json()["ok"] and len(emails_of_kind(env, "delayed")) == 1
    assert agency.rv.revise_calls == 0


def test_not_a_request_is_closed_with_a_note(agency, db, env):  # noqa: F811
    _script(agency, ("escalate", "not_a_request", ["matches_request"]))
    ref = _request(agency)
    req = _req(db, ref)
    assert run(db, req.due_at - timedelta(minutes=30)) == {"approved": 0, "edited": 0, "held": 0, "closed": 1}
    req = _req(db, ref)
    assert req.status == "rejected" and not emails_of_kind(env, "draft") and not emails_of_kind(env, "delayed")
    (note,) = emails_of_kind(env, "closed")
    body = note.get_body(preferencelist=("plain",)).get_content()
    assert "couldn't find an appraisal revision request" in body and "Sorry for the slow reply" not in body
    assert db.get(Account, req.account_id).free_draft_available  # the free draft wasn't used
    assert agency.rv.revise_calls == 0
    assert agency.get("/stip/agency/review/escalations", headers=H).json()["items"] == []


def test_agency_close(agency, db, env):  # noqa: F811
    _script(agency, ("escalate", "not_a_request", []))
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "escalate", "summary": "x"}).json()["detail"] == "close_instead"
    assert agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                       json={"decision": "close", "summary": "Not a revision request."}).json()["ok"]
    assert _req(db, ref).status == "rejected" and len(emails_of_kind(env, "closed")) == 1


def test_close_needs_the_check_to_say_so(agency, db):  # noqa: F811
    _script(agency, FIXABLE)
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    r = agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "close", "summary": "x"})
    assert r.status_code == 409 and _req(db, ref).status == "review"


def test_reopen_hands_an_escalation_back(agency, db, env):  # noqa: F811
    _script(agency, ("escalate", "unsafe", ["no_value_change"]), OK)
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    agency.post(f"/stip/agency/review/{ref}/decision", headers=H, json={"decision": "escalate", "summary": "x"})
    assert agency.get("/stip/agency/review/queue", headers=H).json()["items"] == []
    assert agency.post(f"/stip/agency/review/{ref}/check", headers=H).status_code == 409
    r = agency.post(f"/stip/agency/review/{ref}/reopen", headers=H, json={"summary": "looked again"})
    assert r.json()["reopened"] == 1
    assert [i["ref"] for i in agency.get("/stip/agency/review/queue", headers=H).json()["items"]] == [ref]
    assert agency.get("/stip/agency/review/escalations", headers=H).json()["items"] == []
    assert agency.post(f"/stip/agency/review/{ref}/reopen", headers=H, json={"summary": "x"}).status_code == 409


def test_guard_block_after_an_edit_gets_one_redraft(agency, db, env):  # noqa: F811
    rv = _script(agency, OK)
    ref = _request(agency)
    no = _req(db, ref).current_draft["items"][0]["no"]
    rv.script = [("edit", "", []), OK]
    rv_edits = [{"target": no, "text": "The opinion of value has been increased to $512,000 as requested."}]

    orig = rv.complete

    def complete(**kw):
        out = orig(**kw)
        if out.data.get("verdict") == "edit":
            out.data["edits"] = rv_edits
        return out
    rv.complete = complete
    req = _req(db, ref)
    assert run(db, req.due_at - timedelta(minutes=30))["approved"] == 1
    assert rv.revise_calls == 1 and "value guard blocked" in rv.revise_user
    assert _req(db, ref).status == "sent"


def test_late_draft_apologises_on_time_doesnt(agency, db, env):  # noqa: F811
    _script(agency, OK)
    a = _request(agency, "a@one.example")
    req = _req(db, a)
    run(db, req.due_at + timedelta(minutes=30))
    (late,) = emails_of_kind(env, "draft")
    assert "later than we promised" in html_of(late)
    assert "later than we promised" in late.get_body(preferencelist=("plain",)).get_content()
    b = _request(agency, "b@two.example")
    req = _req(db, b)
    run(db, req.due_at - timedelta(minutes=30))
    drafts = emails_of_kind(env, "draft")
    assert len(drafts) == 2 and "later than we promised" not in html_of(drafts[-1])


def test_a_check_stored_before_review_v2_is_redone(agency, db, env):  # noqa: F811
    _script(agency, FIXABLE, OK)
    ref = _request(agency)
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    req = _req(db, ref)
    legacy = dict(req.review_check)
    legacy.pop("escalate_kind")
    req.review_check = legacy
    db.commit()
    r = agency.post(f"/stip/agency/review/{ref}/resolve", headers=H).json()
    # Checked again under review-v2 (which approves here) instead of guessing the old check's kind.
    assert r["outcome"] == "approved" and r["revisions_used"] == 0 and agency.rv.review_calls == 2
