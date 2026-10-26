"""Outbound adapter interface. `FileOutbound` (development, tests) writes .eml files and never sends;
`PostmarkOutbound` sends through Postmark's API; `ResendOutbound` sends through Resend's API."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path
from typing import Protocol

import httpx

from ..config import get_settings


@dataclass
class OutMessage:
    to: str
    subject: str
    html: str
    text: str
    kind: str
    reply_to: str = ""
    message_id: str = ""
    headers: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.message_id:
            domain = (get_settings().from_email.rsplit("@", 1)[-1].strip(">") or "stiphq.com").lower()
            self.message_id = make_msgid(idstring=uuid.uuid4().hex[:12], domain=domain)


@dataclass
class SendResult:
    provider_id: str


class OutboundAdapter(Protocol):
    name: str

    def send(self, msg: OutMessage) -> SendResult: ...


def build_mime(msg: OutMessage) -> EmailMessage:
    s = get_settings()
    m = EmailMessage()
    m["From"] = s.from_email
    m["To"] = msg.to
    m["Subject"] = msg.subject
    m["Date"] = formatdate(localtime=False)
    m["Message-ID"] = msg.message_id
    if msg.reply_to:
        m["Reply-To"] = msg.reply_to
    for k, v in msg.headers.items():
        m[k] = v
    m.set_content(msg.text)
    m.add_alternative(msg.html, subtype="html")
    return m


class FileOutbound:
    """Development: write each message as an .eml file. Nothing leaves the machine."""

    name = "file"

    def __init__(self, folder: str | None = None) -> None:
        self.folder = Path(folder or get_settings().email_outbox_dir)

    def send(self, msg: OutMessage) -> SendResult:
        self.folder.mkdir(parents=True, exist_ok=True)
        stem = f"{uuid.uuid4().hex[:8]}-{msg.kind}"
        path = self.folder / f"{stem}.eml"
        path.write_bytes(bytes(build_mime(msg)))
        return SendResult(provider_id=f"file:{path.name}")


class PostmarkOutbound:
    name = "postmark"
    URL = "https://api.postmarkapp.com/email"

    def __init__(self, token: str | None = None) -> None:
        self.token = token or get_settings().postmark_server_token
        if not self.token:
            raise RuntimeError("POSTMARK_SERVER_TOKEN is not set")

    def send(self, msg: OutMessage) -> SendResult:
        s = get_settings()
        headers = [{"Name": "Message-ID", "Value": msg.message_id}]
        headers += [{"Name": k, "Value": v} for k, v in msg.headers.items()]
        body = {
            "From": s.from_email,
            "To": msg.to,
            "Subject": msg.subject,
            "HtmlBody": msg.html,
            "TextBody": msg.text,
            "MessageStream": s.postmark_message_stream,
            "Headers": headers,
            "TrackOpens": False,
            "TrackLinks": "None",
            "Tag": msg.kind,
        }
        if msg.reply_to:
            body["ReplyTo"] = msg.reply_to
        r = httpx.post(
            self.URL,
            json=body,
            headers={"X-Postmark-Server-Token": self.token, "Accept": "application/json"},
            timeout=20.0,
        )
        r.raise_for_status()
        return SendResult(provider_id=str(r.json().get("MessageID", "")))


class ResendOutbound:
    """Resend's HTTP API (https://resend.com/docs/api-reference/emails/send-email). Same interface as Postmark.

    Open and click tracking are per-domain settings at Resend and stay off for stiphq.com. The Message-ID header
    is passed through so replies thread the same way they do with Postmark. The tag carries the email kind."""

    name = "resend"
    URL = "https://api.resend.com/emails"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or get_settings().resend_api_key
        if not self.api_key:
            raise RuntimeError("STIP_RESEND_API_KEY (or RESEND_API_KEY) is not set")

    def send(self, msg: OutMessage) -> SendResult:
        s = get_settings()
        headers = {"Message-ID": msg.message_id, **msg.headers}
        body: dict = {
            "from": s.from_email,
            "to": [msg.to],
            "subject": msg.subject,
            "html": msg.html,
            "text": msg.text,
            "headers": headers,
            "tags": [{"name": "kind", "value": re.sub(r"[^A-Za-z0-9_-]", "_", msg.kind or "email")[:256]}],
        }
        if msg.reply_to:
            body["reply_to"] = [msg.reply_to]
        r = httpx.post(
            self.URL,
            json=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                # A retried send with the same message never goes out twice (Resend keeps keys for 24 hours).
                "Idempotency-Key": msg.message_id.strip("<>")[:256],
                "User-Agent": "stip/1",
            },
            timeout=20.0,
        )
        r.raise_for_status()
        return SendResult(provider_id=str(r.json().get("id", "")))


_override: OutboundAdapter | None = None


def set_outbound(adapter: OutboundAdapter | None) -> None:
    global _override
    _override = adapter


def get_outbound() -> OutboundAdapter:
    if _override is not None:
        return _override
    backend = get_settings().email_backend
    if backend == "postmark":
        return PostmarkOutbound()
    if backend == "resend":
        return ResendOutbound()
    return FileOutbound()
