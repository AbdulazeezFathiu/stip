"""Database schema.

Customer text lives in exactly these columns, and the retention job clears all of them:
  RevisionRequest: request_text, notes_text, redactions, draft, draft_edited, guard, feedback
  InboundMessage:  subject, text_body, html_body, raw
LibraryReply.body holds only reply text the appraiser chose to save (redacted), kept until they delete it.
Everything else is metadata: refs, timestamps, counts, statuses.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TZDateTime(TypeDecorator):
    """Always timezone-aware UTC, also on SQLite (which drops tzinfo)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            value = value.astimezone(timezone.utc)
            if dialect.name == "sqlite":
                value = value.replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Account(Base):
    """One per business. Users hang off it so teammates can be added later."""

    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    inbound_localpart: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)

    # billing / entitlement
    plan_status: Mapped[str] = mapped_column(String(32), default="free")  # free|active|trialing|past_due|canceled|unpaid
    paid_through: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    cancel_at_period_end: Mapped[bool] = mapped_column(Boolean, default=False)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    welcomed_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    free_draft_request_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    standing_notes: Mapped[str] = mapped_column(Text, default="")

    users: Mapped[list[User]] = relationship(back_populates="account")

    def is_member(self, now: datetime | None = None) -> bool:
        now = now or utcnow()
        if self.plan_status in ("active", "trialing"):
            return True
        # Cancelled: keep sending requests until the end of the month already paid for.
        if self.plan_status in ("canceled",) and self.paid_through and now < self.paid_through:
            return True
        return False

    @property
    def free_draft_available(self) -> bool:
        return self.free_draft_request_id is None


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100), default="")
    role: Mapped[str] = mapped_column(String(16), default="owner")  # owner | member | admin
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    session_version: Mapped[int] = mapped_column(Integer, default=1)

    account: Mapped[Account] = relationship(back_populates="users")

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


class LoginToken(Base):
    __tablename__ = "login_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(TZDateTime())
    used_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class InboundMessage(Base):
    __tablename__ = "inbound_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(32))
    provider_message_id: Mapped[str] = mapped_column(String(255), default="", index=True)
    from_email: Mapped[str] = mapped_column(String(320), default="")
    to_email: Mapped[str] = mapped_column(String(320), default="")
    kind: Mapped[str] = mapped_column(String(16), default="request")  # request|feedback|cancel|remove|ignored
    attachment_names: Mapped[list] = mapped_column(JSON, default=list)
    received_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    # customer text, cleared by retention
    subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    text_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    html_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # provider JSON, attachment content removed
    deleted_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)


class RevisionRequest(Base):
    __tablename__ = "revision_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ref: Mapped[str] = mapped_column(String(16), unique=True, index=True, default="")
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    inbound_message_id: Mapped[int | None] = mapped_column(ForeignKey("inbound_messages.id"), nullable=True)
    source: Mapped[str] = mapped_column(String(16))  # email | form | dashboard
    form_type: Mapped[str] = mapped_column(String(16), default="Not sure")
    client_due: Mapped[str] = mapped_column(String(120), default="")
    deliver_to: Mapped[str] = mapped_column(String(320))
    first_name: Mapped[str] = mapped_column(String(100), default="")

    received_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow, index=True)
    due_at: Mapped[datetime] = mapped_column(TZDateTime())
    same_day: Mapped[bool] = mapped_column(Boolean, default=True)

    # held_payment | queued | drafting | failed | review | blocked | sent | rejected
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_attempt_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    error_kind: Mapped[str | None] = mapped_column(String(64), nullable=True)  # never customer text
    delay_notice_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    review_alerted_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)  # reviewer emailed
    prompt_version: Mapped[str | None] = mapped_column(String(32), nullable=True)

    item_count: Mapped[int] = mapped_column(Integer, default=0)
    flag_count: Mapped[int] = mapped_column(Integer, default=0)
    redaction_counts: Mapped[dict] = mapped_column(JSON, default=dict)  # {"subject": 1, "loan": 1}; no text
    warnings: Mapped[list] = mapped_column(JSON, default=list)  # codes only

    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    delete_after: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True, index=True)
    text_deleted_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)
    saved_to_library: Mapped[bool] = mapped_column(Boolean, default=False)

    # customer text, cleared by retention
    request_text: Mapped[str | None] = mapped_column(Text, nullable=True)  # redacted
    notes_text: Mapped[str | None] = mapped_column(Text, nullable=True)  # redacted
    redactions: Mapped[list | None] = mapped_column(JSON, nullable=True)  # [{token, kind, original}]
    draft: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # as generated, redacted
    draft_edited: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # after admin edits, redacted
    guard: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # value-guard result incl. excerpts
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_check: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # stip/ai/review.py; has draft text

    account: Mapped[Account] = relationship()

    @property
    def current_draft(self) -> dict | None:
        return self.draft_edited or self.draft


class LibraryReply(Base):
    __tablename__ = "library_replies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text)  # reply text only, identifiers redacted
    source_ref: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class AiCall(Base):
    """One row per model call. Never holds prompt or response text."""

    __tablename__ = "ai_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("revision_requests.id"), nullable=True, index=True)
    model: Mapped[str] = mapped_column(String(64))
    prompt_version: Mapped[str] = mapped_column(String(32))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    ok: Mapped[bool] = mapped_column(Boolean, default=True)
    error_kind: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class Event(Base):
    """Activity feed for the admin view. `detail` is written by code, never copied from customer text."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True, index=True)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("revision_requests.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(48), index=True)
    level: Mapped[str] = mapped_column(String(8), default="info")  # info | alert
    detail: Mapped[str] = mapped_column(String(300), default="")
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow, index=True)


class DeletionLog(Base):
    __tablename__ = "deletion_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ref: Mapped[str] = mapped_column(String(16), default="")
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(String(48))
    basis_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)  # e.g. sent_at
    due_at: Mapped[datetime | None] = mapped_column(TZDateTime(), nullable=True)  # delete_after
    fields: Mapped[list] = mapped_column(JSON, default=list)
    deleted_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class OutboundEmail(Base):
    """Delivery record only. The body is never stored."""

    __tablename__ = "outbound_emails"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("revision_requests.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(32))
    to_email: Mapped[str] = mapped_column(String(320))
    message_id: Mapped[str] = mapped_column(String(255), index=True)
    provider_id: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class StripeEvent(Base):
    __tablename__ = "stripe_events"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    type: Mapped[str] = mapped_column(String(64))
    outcome: Mapped[str] = mapped_column(String(64), default="")
    received_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
