"""Post sample emails to a running API as Postmark inbound webhooks, so the whole flow runs offline.

    uv run python scripts/simulate_inbound.py                       # all five demo samples to drafts@
    uv run python scripts/simulate_inbound.py --sample 4 --to dana-7k2@in.stiphq.com --from dana@example.com
    uv run python scripts/simulate_inbound.py --form --sample 2      # the site's form endpoint instead

The samples are the kit's invented requests in ../demo/*.md: the AMC request is forwarded with the
appraiser's notes written above it, as an appraiser would. Drafts land in the review queue at
/admin; outbound mail is written to api/outbox/*.eml (EMAIL_BACKEND=file).
"""

from __future__ import annotations

import argparse
import re
import sys
import uuid
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT.parent / "demo"


def load_sample(n: int) -> dict:
    path = sorted(DEMO.glob(f"0{n}-*.md"))[0]
    t = path.read_text()
    return {
        "name": path.stem,
        "request": re.search(r"## The revision request.*?```\n(.*?)```", t, re.S).group(1).strip(),
        "notes": re.search(r"## The appraiser's notes.*?\n\n(.*?)\n## ", t, re.S).group(1).strip(),
    }


def postmark(to: str, sender: str, name: str, subject: str, body: str) -> dict:
    return {
        "From": sender, "FromName": name, "FromFull": {"Email": sender, "Name": name, "MailboxHash": ""},
        "To": to, "ToFull": [{"Email": to, "Name": "", "MailboxHash": ""}], "CcFull": [], "OriginalRecipient": to,
        "Subject": subject, "MessageID": str(uuid.uuid4()), "Date": "", "TextBody": body, "HtmlBody": "",
        "StrippedTextReply": "", "Headers": [], "Attachments": [],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:8000", help="API base URL")
    ap.add_argument("--token", default="dev-inbound-token", help="STIP_INBOUND_WEBHOOK_TOKEN")
    ap.add_argument("--to", default="drafts@stiphq.com", help="recipient: the shared address or a personal one")
    ap.add_argument("--from", dest="sender", default="dana@appraisals.example")
    ap.add_argument("--name", default="Dana Appraiser")
    ap.add_argument("--sample", type=int, choices=[1, 2, 3, 4, 5], help="one sample (default: all five)")
    ap.add_argument("--form", action="store_true", help="post to the site's form endpoint instead of email")
    a = ap.parse_args()

    samples = [a.sample] if a.sample else [1, 2, 3, 4, 5]
    ok = True
    with httpx.Client(base_url=a.url, timeout=30) as c:
        for n in samples:
            s = load_sample(n)
            if a.form:
                r = c.post("/stip/intake/form", json={"form": "UAD 3.6", "due": "", "email": a.sender,
                                                     "request": s["request"], "notes": s["notes"], "redacted": True})
            else:
                body = (f"{s['notes']}\n\n---------- Forwarded message ---------\nFrom: Review Desk <review@amc.example>\n"
                        f"Subject: Revision request\n\n{s['request']}")
                r = c.post(f"/stip/inbound/postmark?token={a.token}",
                           json=postmark(a.to, a.sender, a.name, "Fwd: Revision request", body))
            print(f"{s['name']:32} {r.status_code} {r.text[:120]}")
            ok = ok and r.status_code == 200
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
