"""Postmark inbound webhook (JSON). https://postmarkapp.com/developer/webhooks/inbound-webhook"""

from __future__ import annotations

import html
import re

from .base import ParsedInbound


def _html_to_text(h: str) -> str:
    h = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", h)
    h = re.sub(r"(?i)<br\s*/?>", "\n", h)
    h = re.sub(r"(?i)</(p|div|li|tr|h\d)>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    return html.unescape(re.sub(r"\n{3,}", "\n\n", h)).strip()


class PostmarkAdapter:
    name = "postmark"

    def parse(self, payload: dict) -> ParsedInbound:
        if not isinstance(payload, dict) or "From" not in payload:
            raise ValueError("not a Postmark inbound payload")
        from_full = payload.get("FromFull") or {}
        to: list[str] = []
        for key in ("ToFull", "CcFull", "BccFull"):
            for r in payload.get(key) or []:
                if r.get("Email"):
                    to.append(r["Email"])
        if payload.get("OriginalRecipient"):
            to.append(payload["OriginalRecipient"])
        if not to and payload.get("To"):
            to = [a.strip() for a in str(payload["To"]).split(",")]
        headers = {str(h.get("Name", "")).lower(): str(h.get("Value", "")) for h in payload.get("Headers") or []}
        attachments = payload.get("Attachments") or []
        raw = {k: v for k, v in payload.items() if k != "Attachments"}
        raw["Attachments"] = [
            {"Name": a.get("Name"), "ContentType": a.get("ContentType"), "ContentLength": a.get("ContentLength")}
            for a in attachments
        ]
        text = payload.get("TextBody") or ""
        html_body = payload.get("HtmlBody") or ""
        if not text.strip() and html_body:
            text = _html_to_text(html_body)
        return ParsedInbound(
            provider=self.name,
            message_id=str(payload.get("MessageID") or headers.get("message-id", "")),
            from_email=str(from_full.get("Email") or payload.get("From") or "").strip().lower(),
            from_name=str(from_full.get("Name") or payload.get("FromName") or "").strip(),
            to_emails=[t.strip().lower() for t in to if t and "@" in t],
            subject=str(payload.get("Subject") or ""),
            text_body=text,
            html_body=html_body,
            stripped_reply=str(payload.get("StrippedTextReply") or ""),
            headers=headers,
            attachment_names=[str(a.get("Name") or "attachment") for a in attachments],
            raw=raw,
        )


ADAPTERS = {"postmark": PostmarkAdapter()}
