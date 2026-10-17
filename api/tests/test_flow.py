"""The whole product, offline: sign-up, email in, redaction, draft, guard, review, approval, email out,
dashboard, library, payment, retention."""

from __future__ import annotations

import io
import json
import logging
import re
from datetime import timedelta

import pytest

from stip.ai import client as ai_client
from stip.ai.client import StubDraftClient
from stip.models import Account, AiCall, DeletionLog, Event, InboundMessage, LibraryReply, RevisionRequest, utcnow

from .conftest import (
    ADMIN,
    PRICE,
    demo_sample,
    emails_of_kind,
    forward_body,
    html_of,
    post_stripe,
    postmark_payload,
    sign_in,
    stripe_fixture,
    text_of,
)

INBOUND = "/stip/inbound/postmark?token=test-inbound-token"


def sample_draft(n: int) -> dict:
    """The kit's sample reply as a structured draft (tokens in place of identifiers), as Claude would return it."""
    s = demo_sample(n)
    return {
        "opening": "",
        "items": [{"no": "1", "title": "", "condition": "", "group": "needs_input", "page": "", "response": s["draft"]}],
        "closing": "",
    }


def sample4_draft() -> dict:
    return {
        "opening": "Thank you for passing these along. Each sale was considered. Comments are below.",
        "items": [
            {"no": "A", "title": "5108 Cedar Glen Ct (closed 04/2026)", "condition": "A) 5108 Cedar Glen Ct closed 04/2026",
             "group": "needs_input", "page": "",
             "response": "Considered. MLS records show this home was fully remodeled in 2025 and has an inground pool and a lake lot. The subject at [subject] has none of these features and was rated C3."},
            {"no": "B", "title": "221 Marsh Wren Ln (closed 11/2025)", "condition": "B) 221 Marsh Wren Ln closed 11/2025",
             "group": "needs_input", "page": "",
             "response": "Considered. This sale is in Palm Isles, a different market area and amenity package.\n\n> \"Comparables 1 and 2 are in the subject's subdivision.\"\n\n[APPRAISER: confirm the wording above.]"},
            {"no": "C", "title": "39 Harbor View Dr (pending)", "condition": "C) 39 Harbor View Dr pending",
             "group": "answered", "page": "8",
             "response": "This sale has not closed. Pending sales are reported as listings on page 8 for market support."},
        ],
        "closing": "After considering these sales, the comparables selected and the opinion of value were not changed. Loan [loan].",
    }


def admin_client(client, env):
    sign_in(client, env, ADMIN)
    return client


def test_full_flow_offline(client, env, db):
    s4 = demo_sample(4)
    stub = StubDraftClient(fixed=sample4_draft())
    ai_client.set_client(stub)

    # 1. Sign-up by magic link gives a personal forwarding address.
    out = sign_in(client, env, "dana@appraisals.example")
    assert out["redirect"] == "/dashboard"
    me = client.get("/stip/me").json()
    address = me["account"]["forwarding_address"]
    assert re.fullmatch(r"[a-z]+-[a-z0-9]{3}@in\.stiphq\.com", address)
    assert me["account"]["free_draft_available"] and not me["account"]["is_member"]

    # 2. The appraiser forwards an AMC request to that address, notes on top.
    body = forward_body(s4["notes"], s4["request"])
    r = client.post(INBOUND, json=postmark_payload(to=address, from_email="dana@appraisals.example", text=body,
                                                    subject="Fwd: Revision request 66 Heron Point Dr"))
    assert r.status_code == 200 and r.json()["result"] == "request", r.text
    ref = r.json()["ref"]

    # 3. Redaction happened before the model saw anything.
    seen = stub.last_user
    for secret in ("66 Heron Point Dr", "SAMPLE-4004", "Sampleton, FL 34000"):
        assert secret not in seen
    assert "[subject]" in seen and "[loan]" in seen
    assert "5108 Cedar Glen Ct" in seen  # comparable sales stay
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    assert {m["kind"] for m in req.redactions} == {"subject", "loan"}
    assert req.status == "review" and req.is_free

    # A receipt went out at once, naming what was removed.
    receipt = emails_of_kind(env, "received")[-1]
    assert ref in receipt["Subject"] and "removed 1 subject address and 1 loan or file number" in text_of(receipt)

    # 4. The dashboard shows it, in review, with what was removed; no draft before a person approves.
    detail = client.get(f"/stip/requests/{ref}").json()
    assert detail["status"] == "In review" and detail["draft"] is None
    assert {(m["token"], m["original"]) for m in detail["removed"]} >= {("[subject]", "66 Heron Point Dr, Sampleton, FL 34000")}

    # 5. Review queue (admin): cutoff indicator, age, due.
    client.post("/stip/auth/logout")
    admin_client(client, env)
    q = client.get("/stip/admin/queue").json()
    assert q["counts"]["review"] == 1 and q["cutoff"]["label"]
    item = q["items"][0]
    assert item["ref"] == ref and item["due"]["rule"] and "age_label" in item["due"]
    assert item["guard"]["blocked"] is False

    # Admin edits, then approves.
    d = client.get(f"/stip/admin/requests/{ref}").json()
    draft = d["draft"]
    draft["items"][2]["response"] += " See page 8."
    r = client.put(f"/stip/admin/requests/{ref}/draft", json={"draft": draft})
    assert r.status_code == 200 and r.json()["internal_status"] == "review"
    r = client.post(f"/stip/admin/requests/{ref}/approve")
    assert r.status_code == 200, r.text
    assert r.json()["internal_status"] == "sent"

    # 6. The emailed draft has the identifiers restored, the kit template filled, the free-draft block.
    mail = emails_of_kind(env, "draft")[-1]
    html, text = html_of(mail), text_of(mail)
    assert mail["To"] == "dana@appraisals.example"
    assert mail["Subject"] == "Your draft reply: 3 items, 1 flag for you"
    assert "66 Heron Point Dr, Sampleton, FL 34000" in html and "SAMPLE-4004" in html
    assert "[subject]" not in html and "[loan]" not in html
    assert "{{" not in html and "}}" not in html
    assert "See page 8." in html
    assert "Become a founding member" in html and "/api/billing/start?t=" in html  # FREE DRAFT ONLY block
    assert "APPRAISER ONLY." in html
    assert "removed 1 subject address and 1 loan or file number" in html
    assert "will be deleted on" in text

    # 7. Back as the appraiser: the dashboard shows the sent reply; save it to the library.
    client.post("/stip/auth/logout")
    sign_in(client, env, "dana@appraisals.example")
    detail = client.get(f"/stip/requests/{ref}").json()
    assert detail["status"] == "Sent" and detail["delete_on"]
    assert "66 Heron Point Dr" in json.dumps(detail["draft"])
    lib = client.post(f"/stip/requests/{ref}/library", json={"title": "Agent comps reply"}).json()
    assert "66 Heron Point Dr" not in lib["body"] and "SAMPLE-4004" not in lib["body"]
    assert client.get("/stip/library").json()["replies"][0]["title"] == "Agent comps reply"

    # 8. A second request: the free draft is used, so it is held and a checkout link goes out.
    r = client.post("/stip/requests", json={"request": "1. Please correct the year built in the grid.", "notes": "1978 is right."})
    held_ref = r.json()["ref"]
    assert r.json()["status"] == "Waiting for membership"
    pay = emails_of_kind(env, "payment_needed")[-1]
    assert "/api/billing/start?t=" in html_of(pay)

    # 9. Stripe webhook (signed fixture) unlocks membership; the held request is released and drafted.
    stub.fixed = None  # back to the plain stub drafter
    account = db.query(Account).filter(Account.inbound_localpart == address.split("@")[0]).one()
    end = int((utcnow() + timedelta(days=30)).timestamp())
    payload = stripe_fixture("checkout_session_completed", EVT="evt_1", ACCOUNT_ID=account.id, CUSTOMER="cus_1",
                             SUB="sub_1", EMAIL="dana@appraisals.example")
    assert post_stripe(client, payload).json()["outcome"] == "linked"
    payload = stripe_fixture("customer_subscription", EVT="evt_2", ACTION="updated", SUB="sub_1", CUSTOMER="cus_1",
                             STATUS="active", CANCEL_AT_END="false", ENDED_AT="null",
                             METADATA=json.dumps({"product": "stip", "account_id": str(account.id)}),
                             PERIOD_START=int(utcnow().timestamp()), PERIOD_END=end, PRICE=PRICE, AMOUNT=2900)
    assert post_stripe(client, payload).json()["outcome"] == "subscription_active"
    me = client.get("/stip/me").json()
    assert me["account"]["is_member"] and me["account"]["paid_through_label"]
    assert emails_of_kind(env, "welcome"), "welcome email sent"
    welcome = html_of(emails_of_kind(env, "welcome")[-1])
    assert address in welcome and "{{" not in welcome
    db.expire_all()
    held = db.query(RevisionRequest).filter_by(ref=held_ref).one()
    assert held.status in ("queued", "review")  # released; drafted by the background task
    # 10. Paid requests: no upsell block in the draft email.
    client.post("/stip/auth/logout")
    admin_client(client, env)
    if held.status == "queued":
        client.post(f"/stip/admin/requests/{held_ref}/retry")
    r = client.post(f"/stip/admin/requests/{held_ref}/approve")
    assert r.status_code == 200, r.text
    member_mail = html_of(emails_of_kind(env, "draft")[-1])
    assert "Become a founding member" not in member_mail

    # 11. AI calls are logged with prompt version, tokens and latency.
    calls = db.query(AiCall).all()
    assert calls and all(c.prompt_version == "draft-v1" and c.ok for c in calls)


def test_value_change_guard_blocks_and_holds_the_draft(client, env, db):
    bad = sample_draft(4)
    bad["closing"] = "After reviewing the agent's sales, the opinion of value was increased to $455,000."
    ai_client.set_client(StubDraftClient(fixed=bad))
    s4 = demo_sample(4)
    r = client.post("/stip/intake/form", json={"form": "UAD 3.6", "due": "", "email": "lee@example.com",
                                             "request": s4["request"], "notes": s4["notes"], "redacted": True})
    ref = r.json()["ref"]
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    assert req.status == "blocked"
    assert req.guard["blocked"] and req.guard["findings"][0]["where"] == "closing"
    alert = db.query(Event).filter_by(kind="draft.blocked").one()
    assert alert.level == "alert" and "$455,000" not in alert.detail

    admin_client(client, env)
    q = client.get("/stip/admin/queue").json()
    assert q["counts"]["blocked"] == 1 and q["items"][0]["internal_status"] == "blocked"
    # Approving a blocked draft is refused and nothing is sent.
    r = client.post(f"/stip/admin/requests/{ref}/approve")
    assert r.status_code == 409 and r.json()["detail"] == "blocked_by_value_guard"
    assert not emails_of_kind(env, "draft")
    # An edit that still talks about changing the value stays blocked.
    d = client.get(f"/stip/admin/requests/{ref}").json()["draft"]
    d["closing"] = "The opinion of value should be revisited."
    assert client.put(f"/stip/admin/requests/{ref}/draft", json={"draft": d}).json()["internal_status"] == "blocked"
    # Replacing it with the appraiser's own decision (a no-change line backed by the notes) clears it.
    d["closing"] = "After considering these sales, the comparables selected and the opinion of value were not changed."
    r = client.put(f"/stip/admin/requests/{ref}/draft", json={"draft": d})
    assert r.json()["internal_status"] == "review"
    assert client.post(f"/stip/admin/requests/{ref}/approve").status_code == 200
    assert "$455,000" not in html_of(emails_of_kind(env, "draft")[-1])


def test_drafting_failure_is_never_silent(client, env, db):
    ai_client.set_client(StubDraftClient(fail_with="timeout"))
    sign_in(client, env, "kim@example.com")
    r = client.post("/stip/requests", json={"request": "1. Please explain comp 3's date of sale.", "notes": "Only pool sale."})
    ref = r.json()["ref"]
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    assert req.status == "failed" and req.error_kind == "timeout"
    assert db.query(Event).filter_by(kind="draft.failed", level="alert").count() == 1
    delayed = emails_of_kind(env, "delayed")
    assert delayed and ref in delayed[-1]["Subject"]
    assert client.get(f"/stip/requests/{ref}").json()["status"] == "Delayed"
    assert db.query(AiCall).filter_by(ok=False, error_kind="timeout").count() == 1
    # Retry once the model is back: it goes to review; only one delay email was sent.
    ai_client.set_client(StubDraftClient())
    client.post("/stip/auth/logout")
    admin_client(client, env)
    assert client.post(f"/stip/admin/requests/{ref}/retry").json()["internal_status"] == "review"
    assert len(emails_of_kind(env, "delayed")) == 1


def test_site_form_and_shared_address_feed_the_same_pipeline(client, env, db):
    # The site's form (NEXT_PUBLIC_INTAKE_ENDPOINT) with the exact JSON it sends.
    r = client.post("/stip/intake/form", json={"form": "UAD 2.6", "due": "Tomorrow 5 pm", "email": "ana@example.com",
                                             "request": "Loan: 88123456\n1. Please correct the bath count.", "notes": "2.1 is right", "redacted": True})
    assert r.status_code == 200 and r.json()["ok"]
    req = db.query(RevisionRequest).filter_by(ref=r.json()["ref"]).one()
    assert req.source == "form" and req.form_type == "UAD 2.6" and "88123456" not in req.request_text
    # Validation mirrors the form.
    assert client.post("/stip/intake/form", json={"email": "", "request": "x", "redacted": True}).status_code == 422
    assert client.post("/stip/intake/form", json={"email": "a@b.co", "request": "x", "redacted": False}).status_code == 422

    # The mailto version of the same form, sent to drafts@stiphq.com and forwarded into Postmark.
    composed = (
        "Free draft request\n\nForm: UAD 3.6\nDue back to client: Friday\nSend the draft to: office@bolton.example\n"
        "Identifiers removed: yes\n\nREVISION REQUEST, AS RECEIVED\n\nLoan #: 5551234\n1. Explain the 1.38 mile comp.\n\n"
        "MY NOTES\n\nOnly greenbelt sale."
    )
    r = client.post(INBOUND, json=postmark_payload(to="drafts@stiphq.com", from_email="bolton@bolton.example",
                                                    from_name="Bolton, Jim", subject="Free draft request", text=composed))
    assert r.json()["result"] == "request"
    req = db.query(RevisionRequest).filter_by(ref=r.json()["ref"]).one()
    assert req.form_type == "UAD 3.6" and req.client_due == "Friday" and req.deliver_to == "office@bolton.example"
    assert req.notes_text == "Only greenbelt sale." and req.first_name == "Jim"
    assert req.is_free  # first draft for that appraiser


def test_replies_to_our_emails_are_not_new_requests(client, env, db):
    sign_in(client, env, "dana@appraisals.example")
    ref = client.post("/stip/requests", json={"request": "1. Explain comp 2.", "notes": "x"}).json()["ref"]
    client.post("/stip/auth/logout")
    admin_client(client, env)
    client.post(f"/stip/admin/requests/{ref}/approve")
    sent = emails_of_kind(env, "draft")[-1]
    reply = postmark_payload(to="drafts@stiphq.com", from_email="dana@appraisals.example",
                             subject="Re: " + sent["Subject"], text="Thanks, that was useful.",
                             headers=[{"Name": "In-Reply-To", "Value": sent["Message-ID"]}])
    assert client.post(INBOUND, json=reply).json()["result"] == "feedback"
    cancel = postmark_payload(to="drafts@stiphq.com", from_email="dana@appraisals.example", subject="cancel", text="cancel")
    assert client.post(INBOUND, json=cancel).json()["result"] == "cancel"
    assert db.query(RevisionRequest).count() == 1
    assert db.query(Event).filter_by(kind="inbound.cancel", level="alert").count() == 1


def test_customer_text_never_reaches_the_logs(client, env, db):
    buf = io.StringIO()
    handler = logging.StreamHandler(buf)
    logging.getLogger("stip").addHandler(handler)
    s1 = demo_sample(1)
    secret_words = ["418 Larkspur Ct", "SAMPLE-1001", "greenbelt", "Hawthorne Ridge", "Brookhollow"]
    sign_in(client, env, "dana@appraisals.example")
    r = client.post("/stip/requests", json={"request": s1["request"], "notes": s1["notes"]})
    ref = r.json()["ref"]
    client.post("/stip/auth/logout")
    admin_client(client, env)
    client.post(f"/stip/admin/requests/{ref}/approve")
    logging.getLogger("stip").removeHandler(handler)
    out = buf.getvalue()
    assert '"event": "request.received"' in out and '"event": "ai.draft"' in out and '"event": "draft.sent"' in out
    for w in secret_words:
        assert w not in out, w
    # Admin activity carries no customer text either.
    for e in db.query(Event).all():
        for w in secret_words:
            assert w not in e.detail
