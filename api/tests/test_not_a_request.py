"""Regression (2 Nov 2026): the first three "free draft requests" after launch (ST-1006 to ST-1008) were cold pitches
sent to drafts@. Each created an account, got "Got it" and "delayed" emails, two burned three model calls as
`bad_shape` and then sat in `failed`, and the agency's stats reported "3 free drafts asked for, 0 delivered"."""

from __future__ import annotations

from datetime import timedelta

from stip.ai import client as ai_client
from stip.ai.client import StubDraftClient
from stip.inbound.split import looks_like_request
from stip.models import Account, AiCall, Event, InboundMessage, RevisionRequest, User, utcnow
from stip.pipeline import retry_failed

from .conftest import emails_of_kind, postmark_payload
from .test_agency_review import H, agency  # noqa: F401 - the fixture

INBOUND = "/stip/inbound/postmark?token=test-inbound-token"

APP_PITCH = ("Hi \n\nNeed an Android or iOS app?\n\nWe build custom mobile apps with an India-based team, starting at "
             "USD 12/hour.\n\nReply with your idea and I'll send a quick estimate.\n\nBest,\nKevin\n\nP.S. Reply \"NO\" "
             "if you'd rather not receive future emails.")
SEO_PITCH = ("Hi,\nRegister stiphq.com in Search Engines to start appearing in search results!\n"
             "Visit: https://indexregister.example/?src=vps\n\nReply with \"unsubscribe\" if you are not the owner.")


def test_screen_tells_pitches_from_requests():
    assert not looks_like_request("Building something mobile? | www.in.stiphq.com", APP_PITCH)
    assert not looks_like_request("Is stiphq.com showing up in Google yet?", SEO_PITCH)  # "stiphq.com" is not "stip"
    assert looks_like_request("Fwd: Revision request", "1. Please explain why comp 2 is over a mile away.")
    assert looks_like_request("Re: loan 123", "The underwriter wants the GLA adjustment explained.")
    assert looks_like_request("stips", "Got these stips back from the AMC today, can you help?")


def test_a_cold_pitch_gets_no_account_no_draft_and_no_reply(agency, env, db):  # noqa: F811
    client = agency
    for i, (subject, text) in enumerate((("Building something mobile?", APP_PITCH),
                                         ("Is stiphq.com showing up in Google yet?", SEO_PITCH))):
        p = postmark_payload(to="drafts@stiphq.com", from_email=f"sales{i}@vendor.example", subject=subject, text=text,
                             message_id=f"pm-pitch-{i}")
        assert client.post(INBOUND, json=p).json()["result"] == "not_a_request"
    assert db.query(RevisionRequest).count() == 0
    assert db.query(User).count() == 0 and db.query(Account).count() == 0
    assert db.query(AiCall).count() == 0
    assert {m.kind for m in db.query(InboundMessage)} == {"not_a_request"}
    assert db.query(Event).filter_by(kind="inbound.not_a_request").count() == 2
    for kind in ("received", "delayed", "unreadable", "closed"):
        assert emails_of_kind(env, kind) == []
    stats = client.get("/stip/agency/stats/daily", params={"day": utcnow().date().isoformat()}, headers=H).json()
    assert stats["day_counts"]["free_draft_requests"] == 0 and stats["day_counts"]["requests_received"] == 0


def test_a_draft_with_no_items_closes_the_request_without_retries(agency, env, db):  # noqa: F811
    client = agency
    """If a pitch gets past the screen, the model answers with no items. That is not a request: close it once,
    keep the free draft unused, no "delayed" email, no retries, and the stats don't count it."""
    ai_client.set_client(StubDraftClient(fixed={"opening": "", "items": [], "closing": ""}))
    p = postmark_payload(to="drafts@stiphq.com", from_email="pitch@vendor.example", subject="Partnership",
                         text="We help appraisal firms grow. Can we talk about a partnership this week?",
                         message_id="pm-pitch-x")
    assert client.post(INBOUND, json=p).json()["result"] == "request"
    req = db.query(RevisionRequest).one()
    db.refresh(req)
    assert req.status == "rejected" and req.error_kind == "not_a_request" and req.attempts == 1
    assert req.account.free_draft_request_id is None
    assert emails_of_kind(env, "delayed") == []
    assert len(emails_of_kind(env, "unreadable")) == 1
    # The worker never retries it.
    assert retry_failed(db, utcnow() + timedelta(hours=1)) == 0
    assert db.query(AiCall).count() == 1
    assert db.query(Event).filter_by(kind="request.not_a_request").count() == 1
    stats = client.get("/stip/agency/stats/daily", params={"day": utcnow().date().isoformat()}, headers=H).json()
    assert stats["day_counts"]["free_draft_requests"] == 0 and stats["day_counts"]["not_a_request"] == 1
    assert stats["now"]["drafts_failed_open"] == 0
