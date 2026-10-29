"""The agency's daily counts: auth, the UTC-day window, and no customer details in the payload."""

from __future__ import annotations

from datetime import timedelta

from stip.models import Account, Event, utcnow

from .test_agency_review import H, _request, agency  # noqa: F401 - the fixture


def test_off_without_token(client):
    assert client.get("/stip/agency/stats/daily").status_code == 404


def test_bad_token(agency):  # noqa: F811
    assert agency.get("/stip/agency/stats/daily", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_counts_today_and_yesterday(agency, db):  # noqa: F811
    today = utcnow().date().isoformat()
    ref = _request(agency)
    _request(agency, email="lee@valuers.example")
    agency.post(f"/stip/agency/review/{ref}/check", headers=H)
    agency.post(f"/stip/agency/review/{ref}/decision", headers=H,
                json={"decision": "approve", "summary": "Checked items against notes; no value language."})
    acct = db.query(Account).first()
    db.add(Event(kind="billing.member", detail="Membership active", account_id=acct.id))
    db.commit()

    r = agency.get(f"/stip/agency/stats/daily?day={today}", headers=H)
    assert r.status_code == 200, r.text
    body = r.json()
    c = body["day_counts"]
    assert body["day"] == today and body["window"] == "UTC day"
    assert c["requests_received"] == 2 and c["free_draft_requests"] == 2
    assert c["drafts_generated"] == 2
    assert c["drafts_delivered"] == 1 and c["drafts_delivered_free"] == 1
    assert c["delivered_after_agency_review"] == 1 and c["delivered_after_admin_review"] == 0
    assert c["members_joined"] == 1
    assert body["since_launch"]["requests_received"] == 2
    assert body["now"]["drafts_waiting_review"] == 1

    blob = r.text
    assert ref not in blob and "dana@" not in blob and "lee@" not in blob and "Heron" not in blob
    # attribution: hashes of the reply addresses only, so the agency can match people it already wrote to
    import hashlib
    hs = {x["h"] for x in body["request_senders"]}
    assert hashlib.sha256(b"lee@valuers.example").hexdigest() in hs and len(body["request_senders"]) == 2
    assert all(x["free"] is True for x in body["request_senders"])

    # The default day is yesterday (UTC): nothing happened then.
    y = agency.get("/stip/agency/stats/daily", headers=H).json()
    assert y["day"] == (utcnow().date() - timedelta(days=1)).isoformat()
    assert all(v == 0 for v in y["day_counts"].values()) and y["request_senders"] == []
    assert y["since_launch"]["drafts_delivered"] == 1


def test_bad_day(agency):  # noqa: F811
    assert agency.get("/stip/agency/stats/daily?day=yesterday", headers=H).status_code == 422
