"""JSON shapes for the dashboard and the admin view."""

from __future__ import annotations

from datetime import datetime

from .mailer import personal_address
from .models import Account, LibraryReply, RevisionRequest, User, utcnow
from .pipeline import restore_draft
from .redact import describe, restore
from .timeutil import fmt_ct, fmt_date_long, fmt_minutes

APPRAISER_STATUS = {
    "held_payment": "Waiting for membership",
    "queued": "In review",
    "drafting": "In review",
    "review": "In review",
    "blocked": "In review",
    "failed": "Delayed",
    "sent": "Sent",
    "rejected": "Closed",
    "withdrawn": "Withdrawn",
}


def iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def due_info(req: RevisionRequest, now: datetime | None = None) -> dict:
    now = now or utcnow()
    end = req.sent_at or now
    age = int((end - req.received_at).total_seconds() // 60)
    to_due = int((req.due_at - now).total_seconds() // 60)
    done = req.status in ("sent", "rejected", "withdrawn", "held_payment")
    if done:
        state = "met" if req.sent_at and req.sent_at <= req.due_at else ("late" if req.sent_at else "closed")
        label = {"met": "Delivered on time", "late": "Delivered late", "closed": "Closed"}[state]
    elif to_due < 0:
        state, label = "overdue", f"Overdue by {fmt_minutes(-to_due)}"
    elif to_due <= 120:
        state, label = "due_soon", f"Due in {fmt_minutes(to_due)}"
    else:
        state, label = "on_track", f"Due in {fmt_minutes(to_due)}"
    return {
        "received_ct": fmt_ct(req.received_at),
        "due_ct": fmt_ct(req.due_at),
        "same_day": req.same_day,
        "rule": "Same day (in by 2 pm CT)" if req.same_day else "Next business day by noon CT",
        "age_minutes": age,
        "age_label": fmt_minutes(age),
        "minutes_to_due": to_due,
        "state": state,
        "label": label,
    }


def account_view(account: Account, user: User) -> dict:
    now = utcnow()
    return {
        "user": {"email": user.email, "first_name": user.first_name, "role": user.role, "is_admin": user.is_admin},
        "account": {
            "forwarding_address": personal_address(account),
            "plan_status": account.plan_status,
            "is_member": account.is_member(now),
            "free_draft_available": account.free_draft_available,
            "paid_through": iso(account.paid_through),
            "paid_through_label": fmt_date_long(account.paid_through),
            "cancel_at_period_end": account.cancel_at_period_end,
            "standing_notes": account.standing_notes,
            "has_billing": bool(account.stripe_customer_id),
        },
    }


def request_summary(req: RevisionRequest) -> dict:
    return {
        "ref": req.ref,
        "source": req.source,
        "status": APPRAISER_STATUS.get(req.status, req.status),
        "received_ct": fmt_ct(req.received_at),
        "due_ct": fmt_ct(req.due_at),
        "sent_ct": fmt_ct(req.sent_at),
        "delete_on": fmt_date_long(req.delete_after) if req.delete_after and not req.text_deleted_at else "",
        "deleted": bool(req.text_deleted_at),
        "deleted_ct": fmt_ct(req.text_deleted_at),
        "items": req.item_count,
        "flags": req.flag_count,
        "form": req.form_type,
        "is_free": req.is_free,
        "saved_to_library": req.saved_to_library,
    }


def request_detail_for_appraiser(req: RevisionRequest) -> dict:
    out = request_summary(req)
    mapping = req.redactions or []
    out["removed"] = [{"token": m["token"], "kind": m["kind"], "original": m["original"]} for m in mapping]
    out["removed_summary"] = describe(mapping)
    if req.text_deleted_at:
        out.update(request=None, notes=None, draft=None)
        return out
    out["request"] = restore(req.request_text or "", mapping)
    out["notes"] = restore(req.notes_text or "", mapping)
    out["draft"] = restore_draft(req.current_draft, mapping) if req.status == "sent" and req.current_draft else None
    return out


def request_for_admin(req: RevisionRequest, owner_email: str = "") -> dict:
    out = request_summary(req)
    out.update(
        id=req.id,
        internal_status=req.status,
        account_email=owner_email,
        deliver_to=req.deliver_to,
        due=due_info(req),
        attempts=req.attempts,
        error_kind=req.error_kind,
        warnings=req.warnings or [],
        redaction_counts=req.redaction_counts or {},
        guard=req.guard,
        client_due=req.client_due,
        prompt_version=req.prompt_version,
    )
    return out


def request_detail_for_admin(req: RevisionRequest, owner_email: str = "") -> dict:
    out = request_for_admin(req, owner_email)
    mapping = req.redactions or []
    out.update(
        request_redacted=req.request_text,
        notes_redacted=req.notes_text,
        removed=mapping,
        draft=req.current_draft,
        draft_original=req.draft,
        edited=req.draft_edited is not None,
        restored_preview=restore_draft(req.current_draft, mapping) if req.current_draft else None,
        feedback=req.feedback,
        review_check={k: v for k, v in (req.review_check or {}).items() if k != "edited_draft"} or None,
    )
    return out


def library_view(lib: LibraryReply) -> dict:
    return {"id": lib.id, "title": lib.title, "body": lib.body, "source_ref": lib.source_ref,
            "created_ct": fmt_ct(lib.created_at)}
