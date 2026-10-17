"""The whole flow in one process, offline, with a readable report. No network, no real email, no AI calls.

    uv run python scripts/e2e_offline.py

Steps: magic-link sign-up -> email to the personal address -> redaction -> draft (stub model) -> review
queue -> admin approval -> .eml with identifiers restored -> dashboard -> held second request -> signed
Stripe webhook fixtures -> membership + release -> a value-changing draft blocked by the guard -> retention
deletion at the 7-day mark. Exits non-zero if any check fails.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

work = Path(tempfile.mkdtemp(prefix="stip-e2e-"))
os.environ.update(
    APP_ENV="test", DATABASE_URL=f"sqlite:///{work / 'e2e.db'}", SESSION_SECRET="e2e-secret-key-0123456789abcdef012345",
    STIP_SITE_URL="https://stiphq.com", STIP_ADMIN_EMAILS="subomi@example.com", STIP_FOUNDER_NAME="Sam Example",
    STIP_BUSINESS_ADDRESS="1 Example St, Austin, TX 78701", STIP_INBOUND_WEBHOOK_TOKEN="test-inbound-token",
    STIP_EMAIL_BACKEND="file", STIP_EMAIL_OUTBOX_DIR=str(work / "outbox"), STIP_AI_BACKEND="stub", ANTHROPIC_API_KEY="",
    STIP_STRIPE_SECRET_KEY="", STIP_STRIPE_WEBHOOK_SECRET="whsec_test_offline_only", STIP_STRIPE_PRICE_ID="price_1URLprItIqiu5PpOewXljkED",
    STIP_STRIPE_PAYMENT_LINK="https://buy.stripe.com/fZuaEYaET6Cl3Xa3A00gw04",
)

from fastapi.testclient import TestClient  # noqa: E402

from stip.ai import client as ai_client  # noqa: E402
from stip.ai.client import StubDraftClient  # noqa: E402
from stip.db import SessionLocal  # noqa: E402
from app import create_app  # noqa: E402
from stip.models import Account, RevisionRequest, utcnow  # noqa: E402
from stip.retention import run_retention  # noqa: E402
from tests.conftest import (  # noqa: E402
    demo_sample, emails_of_kind, forward_body, html_of, post_stripe, postmark_payload, sign_in, stripe_fixture,
)

failures = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global failures
    print(f"  [{'PASS' if cond else 'FAIL'}] {label}{(': ' + detail) if detail else ''}")
    failures += 0 if cond else 1


def main() -> int:
    inbound = "/stip/inbound/postmark?token=test-inbound-token"
    with TestClient(create_app(), base_url="https://testserver") as c:
        db = SessionLocal()
        print("1. Sign-up by magic link")
        sign_in(c, work, "dana@appraisals.example")
        me = c.get("/stip/me").json()
        addr = me["account"]["forwarding_address"]
        check("personal forwarding address", addr.endswith("@in.stiphq.com"), addr)

        print("2. Email in (forward to the personal address), redaction, draft, guard")
        # A draft as the model would return it: it refers to the tokens, never the real identifiers.
        stub = StubDraftClient(fixed={
            "opening": "Thank you for the review. Responses to each item are below.",
            "items": [{"no": "1", "title": "Comparable 2 distance (1.38 miles)", "condition": "1. Comparable 2 ...",
                       "group": "needs_input", "page": "9",
                       "response": "Comparable 2 is the only recent sale with a greenbelt lot, which [subject] also has. "
                                   "Location commentary is on page 9."}],
            "closing": "No change to the comparables, adjustments or opinion of value resulted from this request "
                       "(loan [loan]).\n\n[APPRAISER: confirm the last sentence reflects your conclusion.]",
        })
        ai_client.set_client(stub)
        s = demo_sample(1)
        r = c.post(inbound, json=postmark_payload(to=addr, from_email="dana@appraisals.example",
                                                  text=forward_body(s["notes"], s["request"])))
        ref = r.json().get("ref")
        check("accepted as a request", r.json().get("result") == "request", ref or r.text)
        check("model never saw the subject address or loan number",
              "418 Larkspur Ct" not in stub.last_user and "SAMPLE-1001" not in stub.last_user)
        req = db.query(RevisionRequest).filter_by(ref=ref).one()
        check("mapping stored", {m["kind"] for m in req.redactions} == {"subject", "loan"}, json.dumps(req.redaction_counts))
        check("in the review queue", req.status == "review", req.status)

        print("3. Review queue and approval (admin)")
        c.post("/stip/auth/logout")
        sign_in(c, work, "subomi@example.com")
        q = c.get("/stip/admin/queue").json()
        check("queue shows cutoff and age", bool(q["cutoff"]["label"]) and "age_label" in q["items"][0]["due"],
              f"{q['cutoff']['label']} | oldest {q['oldest_age_label'] or '0 min'}")
        r = c.post(f"/stip/admin/requests/{ref}/approve")
        check("approved and sent", r.status_code == 200 and r.json()["internal_status"] == "sent")
        mail = emails_of_kind(work, "draft")[-1]
        html = html_of(mail)
        check("outbound .eml written", True, mail["Subject"])
        check("identifiers restored in the email", "418 Larkspur Ct" in html and "SAMPLE-1001" in html
              and "[subject]" not in html and "[loan]" not in html)
        check("free-draft upsell block present", "Become a founding member" in html)

        print("4. Dashboard")
        c.post("/stip/auth/logout")
        sign_in(c, work, "dana@appraisals.example")
        d = c.get(f"/stip/requests/{ref}").json()
        check("dashboard shows the sent draft", d["status"] == "Sent" and d["draft"] is not None, f"delete on {d['delete_on']}")
        ai_client.set_client(StubDraftClient())
        r = c.post("/stip/requests", json={"request": "1. Correct the year built.", "notes": "1978"}).json()
        check("second request held for payment", r["status"] == "Waiting for membership", r["ref"])

        print("5. Stripe webhook fixtures unlock the paid features")
        acct = db.query(Account).filter(Account.inbound_localpart == addr.split("@")[0]).one()
        out = post_stripe(c, stripe_fixture("checkout_session_completed", EVT="evt_e2e1", ACCOUNT_ID=acct.id,
                                            CUSTOMER="cus_e2e", SUB="sub_e2e", EMAIL="dana@appraisals.example")).json()
        check("checkout.session.completed", out["outcome"] == "linked", out["outcome"])
        me = c.get("/stip/me").json()
        check("member now", me["account"]["is_member"])
        check("welcome email sent", bool(emails_of_kind(work, "welcome")))
        check("held request released", c.get(f"/stip/requests/{r['ref']}").json()["status"] == "In review")

        print("6. Value-change guard")
        bad = {"opening": "", "items": [{"no": "1", "title": "Comps", "condition": "", "group": "needs_input", "page": "",
                                         "response": "Considered."}],
               "closing": "Based on these sales the opinion of value was increased to $455,000."}
        ai_client.set_client(StubDraftClient(fixed=bad))
        r = c.post("/stip/requests", json={"request": "1. Please consider these sales.", "notes": "No change."}).json()
        db.expire_all()
        blocked = db.query(RevisionRequest).filter_by(ref=r["ref"]).one()
        check("draft that changes the value is blocked", blocked.status == "blocked",
              json.dumps(blocked.guard["findings"][0]["rule"]))
        c.post("/stip/auth/logout")
        sign_in(c, work, "subomi@example.com")
        r2 = c.post(f"/stip/admin/requests/{blocked.ref}/approve")
        check("approval refused while blocked", r2.status_code == 409, r2.json().get("detail"))

        print("7. Retention")
        db.expire_all()
        sent = db.query(RevisionRequest).filter_by(ref=ref).one()
        n0 = run_retention(db, now=sent.sent_at + timedelta(days=6))["requests"]
        n1 = run_retention(db, now=sent.delete_after + timedelta(minutes=15))["requests"]
        db.commit()
        db.refresh(sent)
        check("not deleted at 6 days", n0 == 0)
        check("deleted before 7 days after sending", n1 >= 1 and sent.request_text is None and sent.redactions is None
              and sent.text_deleted_at < sent.sent_at + timedelta(days=7), str(sent.text_deleted_at - sent.sent_at))
        db.close()
    print(f"\n{'ALL CHECKS PASSED' if not failures else f'{failures} CHECK(S) FAILED'}  (outbox: {work / 'outbox'})")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
