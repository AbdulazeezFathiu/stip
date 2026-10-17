"""The site promises: "We delete your request and the draft within 7 days of sending the draft, unless you
ask us to keep the reply in your library." These tests hold the job to exactly that."""

from __future__ import annotations

from datetime import timedelta

from stip.models import DeletionLog, InboundMessage, LibraryReply, RevisionRequest, utcnow
from stip.retention import REQUEST_FIELDS, run_retention

from .conftest import ADMIN, demo_sample, forward_body, postmark_payload, sign_in

INBOUND = "/stip/inbound/postmark?token=test-inbound-token"


def _sent_request(client, env, db, save_to_library=False):
    s = demo_sample(2)
    user = sign_in(client, env, "dana@appraisals.example")
    me = client.get("/stip/me").json()
    r = client.post(INBOUND, json=postmark_payload(to=me["account"]["forwarding_address"], from_email="dana@appraisals.example",
                                                    text=forward_body(s["notes"], s["request"])))
    ref = r.json()["ref"]
    client.post("/stip/auth/logout")
    sign_in(client, env, ADMIN)
    assert client.post(f"/stip/admin/requests/{ref}/approve").status_code == 200
    client.post("/stip/auth/logout")
    sign_in(client, env, "dana@appraisals.example")
    if save_to_library:
        assert client.post(f"/stip/requests/{ref}/library", json={}).status_code == 200
    db.expire_all()
    return db.query(RevisionRequest).filter_by(ref=ref).one()


def test_deleted_within_seven_days_of_sending_and_not_before(client, env, db):
    req = _sent_request(client, env, db)
    sent = req.sent_at
    assert req.delete_after <= sent + timedelta(days=7)
    assert req.delete_after >= sent + timedelta(days=6, hours=22)

    # Six days later: nothing is deleted.
    assert run_retention(db, now=sent + timedelta(days=6))["requests"] == 0
    db.commit()
    db.refresh(req)
    assert req.request_text and req.draft and req.redactions

    # The job runs every 15 minutes, so its first run past delete_after is still inside 7 days.
    run_at = req.delete_after + timedelta(minutes=15)
    assert run_at < sent + timedelta(days=7)
    assert run_retention(db, now=run_at)["requests"] == 1
    db.commit()
    db.refresh(req)
    for f in REQUEST_FIELDS:
        assert getattr(req, f) is None, f
    assert req.text_deleted_at == run_at
    msg = db.get(InboundMessage, req.inbound_message_id)
    assert msg.text_body is None and msg.subject is None and msg.raw is None and msg.html_body is None
    log = db.query(DeletionLog).filter_by(ref=req.ref).one()
    assert log.reason == "retention_7d" and "request_text" in log.fields and "inbound.text_body" in log.fields
    # Metadata survives so the dashboard can show the history.
    detail = client.get(f"/stip/requests/{req.ref}").json()
    assert detail["deleted"] and detail["request"] is None and detail["draft"] is None and detail["status"] == "Sent"
    # Running again does nothing.
    assert run_retention(db, now=run_at + timedelta(days=1))["requests"] == 0


def test_saved_reply_survives_but_request_does_not(client, env, db):
    req = _sent_request(client, env, db, save_to_library=True)
    run_retention(db, now=req.sent_at + timedelta(days=7))
    db.commit()
    db.refresh(req)
    assert req.request_text is None and req.redactions is None
    lib = db.query(LibraryReply).one()
    assert lib.body and "2207 Mesquite Bend" not in lib.body and "SAMPLE-2002" not in lib.body
    assert client.get("/stip/library").json()["replies"]
    assert client.delete(f"/stip/library/{lib.id}").json()["ok"]
    assert db.query(LibraryReply).count() == 0


def test_requests_that_never_get_a_draft_are_deleted_too(client, env, db):
    sign_in(client, env, "kim@example.com")
    first = client.post("/stip/requests", json={"request": "1. Please explain comp 3.", "notes": ""}).json()["ref"]
    held = client.post("/stip/requests", json={"request": "1. Please correct the bath count.", "notes": ""}).json()["ref"]
    db.expire_all()
    h = db.query(RevisionRequest).filter_by(ref=held).one()
    assert h.status == "held_payment" and h.delete_after <= h.received_at + timedelta(days=7)
    run_retention(db, now=h.received_at + timedelta(days=7))
    db.commit()
    db.refresh(h)
    assert h.request_text is None
    # An open request in the queue is not deleted by the job; the admin sees its age instead.
    f = db.query(RevisionRequest).filter_by(ref=first).one()
    assert f.request_text is not None


def test_appraiser_can_delete_now(client, env, db):
    sign_in(client, env, "kim@example.com")
    ref = client.post("/stip/requests", json={"request": "1. Please explain comp 3.", "notes": "x"}).json()["ref"]
    out = client.delete(f"/stip/requests/{ref}").json()
    assert out["deleted"] and out["status"] == "Withdrawn"
    db.expire_all()
    req = db.query(RevisionRequest).filter_by(ref=ref).one()
    assert req.request_text is None and req.draft is None
    # The free draft wasn't delivered, so it is still available.
    assert client.get("/stip/me").json()["account"]["free_draft_available"]


def test_feedback_and_cancel_emails_are_cleared_after_seven_days(client, env, db):
    client.post(INBOUND, json=postmark_payload(to="drafts@stiphq.com", from_email="x@example.com", subject="cancel", text="cancel"))
    msg = db.query(InboundMessage).one()
    assert msg.kind == "cancel" and msg.text_body
    assert run_retention(db, now=utcnow() + timedelta(days=6))["inbound"] == 0
    assert run_retention(db, now=utcnow() + timedelta(days=7))["inbound"] == 1
    db.commit()
    db.refresh(msg)
    assert msg.text_body is None and msg.raw is None


def test_retention_cli_and_admin_trigger(client, env, db):
    from stip.jobs import run_jobs

    assert run_jobs()["deleted"] == {"requests": 0, "inbound": 0}
    sign_in(client, env, ADMIN)
    assert client.post("/stip/admin/jobs/retention").json() == {"requests": 0, "inbound": 0}
