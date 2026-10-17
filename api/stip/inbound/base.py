"""Inbound adapter interface. Postmark is the first implementation; Mailgun or Cloudflare Email
Workers can be added by writing another `parse()` that returns the same `ParsedInbound`."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ParsedInbound:
    provider: str
    message_id: str
    from_email: str
    from_name: str
    to_emails: list[str]  # every recipient address we might own (To, Cc, OriginalRecipient)
    subject: str
    text_body: str
    html_body: str
    stripped_reply: str
    headers: dict[str, str]
    attachment_names: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict)  # provider JSON with attachment content removed

    @property
    def in_reply_to(self) -> str:
        return self.headers.get("in-reply-to", "") or self.headers.get("references", "")


class InboundAdapter(Protocol):
    name: str

    def parse(self, payload: dict) -> ParsedInbound: ...
