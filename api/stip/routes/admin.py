"""Admin (Subomi): the review queue, accounts and recent activity."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import accounts
from ..db import get_db
from ..deps import admin_user
from ..models import Account, AiCall, DeletionLog, Event, RevisionRequest, User, utcnow
from ..pipeline import OPEN_STATUSES, PipelineError, approve, draft_request, reject, save_edit
from ..retention import run_retention
from ..timeutil import cutoff_status, fmt_ct, fmt_minutes
from ..views import due_info, request_detail_for_admin, request_for_admin

router = APIRouter(prefix="/stip/admin", tags=["admin"])


def _owner_email(db: Session, account_id: int) -> str:
    u = db.query(User).filter(User.account_id == account_id).order_by(User.id).first()
    return u.email if u else ""


def _get(db: Session, ref: str) -> RevisionRequest:
    req = db.query(RevisionRequest).filter(RevisionRequest.ref == ref).first()
    if not req:
        raise HTTPException(404, "not_found")
    return req


def _pipeline_error(e: PipelineError):
    raise HTTPException(e.status, e.code)


@router.get("/queue")
def queue(admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    now = utcnow()
    rows = (
        db.query(RevisionRequest)
        .filter(RevisionRequest.status.in_(OPEN_STATUSES))
        .order_by(RevisionRequest.due_at.asc(), RevisionRequest.received_at.asc())
        .all()
    )
    items = [request_for_admin(r, _owner_email(db, r.account_id)) for r in rows]
    oldest = max((now - r.received_at for r in rows), default=None)
    cs = cutoff_status(now)
    return {
        "now_ct": cs.now_ct,
        "cutoff": {
            "label": cs.label,
            "business_day": cs.business_day,
            "before_cutoff": cs.before_cutoff,
            "minutes_left": cs.minutes_left,
            "cutoff_ct": fmt_ct(cs.cutoff_at),
        },
        "counts": {
            "open": len(rows),
            "review": sum(r.status == "review" for r in rows),
            "blocked": sum(r.status == "blocked" for r in rows),
            "failed": sum(r.status == "failed" for r in rows),
            "drafting": sum(r.status in ("queued", "drafting") for r in rows),
            "overdue": sum(due_info(r, now)["state"] == "overdue" for r in rows),
            "due_today_same_day": sum(r.same_day for r in rows),
        },
        "oldest_age_minutes": int(oldest.total_seconds() // 60) if oldest else 0,
        "oldest_age_label": fmt_minutes(int(oldest.total_seconds() // 60)) if oldest else "",
        "items": items,
    }


@router.get("/requests/{ref}")
def get_request(ref: str, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    req = _get(db, ref)
    return request_detail_for_admin(req, _owner_email(db, req.account_id))


class DraftIn(BaseModel):
    draft: dict


@router.put("/requests/{ref}/draft")
def edit_draft(ref: str, body: DraftIn, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    req = _get(db, ref)
    try:
        save_edit(db, req, body.draft)
    except PipelineError as e:
        _pipeline_error(e)
    accounts.event(db, "draft.edited", f"{req.ref} edited by admin; guard {'blocked' if req.status == 'blocked' else 'passed'}",
                   account_id=req.account_id, request_id=req.id)
    db.commit()
    return request_detail_for_admin(req, _owner_email(db, req.account_id))


@router.post("/requests/{ref}/approve")
def approve_request(ref: str, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    req = _get(db, ref)
    try:
        approve(db, req, admin)
    except PipelineError as e:
        db.commit()  # keep a status change to "blocked" if approve() found one
        _pipeline_error(e)
    db.commit()
    return request_detail_for_admin(req, _owner_email(db, req.account_id))


class RejectIn(BaseModel):
    message: str = ""


@router.post("/requests/{ref}/reject")
def reject_request(ref: str, body: RejectIn, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    req = _get(db, ref)
    try:
        reject(db, req, admin, body.message)
    except PipelineError as e:
        _pipeline_error(e)
    db.commit()
    return request_detail_for_admin(req, _owner_email(db, req.account_id))


@router.post("/requests/{ref}/retry")
def retry(ref: str, tasks: BackgroundTasks, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    req = _get(db, ref)
    if req.status not in ("failed", "queued", "review", "blocked"):
        raise HTTPException(409, "not_retryable")
    req.status = "queued" if req.status != "failed" else "failed"
    try:
        draft_request(db, req)
    except PipelineError as e:
        _pipeline_error(e)
    db.commit()
    return request_detail_for_admin(req, _owner_email(db, req.account_id))


@router.post("/events/{event_id}/resolve")
def resolve_event(event_id: int, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    e = db.get(Event, event_id)
    if not e:
        raise HTTPException(404, "not_found")
    e.resolved = True
    db.commit()
    return {"ok": True}


@router.get("/overview")
def overview(admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    now = utcnow()
    accts = db.query(Account).order_by(Account.created_at.desc()).limit(200).all()
    counts = dict(
        db.query(RevisionRequest.account_id, func.count(RevisionRequest.id)).group_by(RevisionRequest.account_id).all()
    )
    sent_counts = dict(
        db.query(RevisionRequest.account_id, func.count(RevisionRequest.id))
        .filter(RevisionRequest.status == "sent")
        .group_by(RevisionRequest.account_id)
        .all()
    )
    events = db.query(Event).order_by(Event.created_at.desc()).limit(60).all()
    alerts = db.query(Event).filter(Event.level == "alert", Event.resolved.is_(False)).order_by(Event.created_at.desc()).all()
    week = now - timedelta(days=7)
    sent_week = db.query(RevisionRequest).filter(RevisionRequest.sent_at >= week).all()
    on_time = sum(1 for r in sent_week if r.sent_at <= r.due_at)
    calls = db.query(AiCall).filter(AiCall.created_at >= week).all()
    deletions = db.query(DeletionLog).order_by(DeletionLog.deleted_at.desc()).limit(20).all()
    pending_deletions = (
        db.query(RevisionRequest)
        .filter(RevisionRequest.text_deleted_at.is_(None), RevisionRequest.delete_after.is_not(None))
        .count()
    )
    return {
        "accounts": [
            {
                "id": a.id,
                "email": _owner_email(db, a.id),
                "forwarding": a.inbound_localpart,
                "plan_status": a.plan_status,
                "member": a.is_member(now),
                "free_used": not a.free_draft_available,
                "paid_through_ct": fmt_ct(a.paid_through),
                "requests": counts.get(a.id, 0),
                "sent": sent_counts.get(a.id, 0),
                "created_ct": fmt_ct(a.created_at),
            }
            for a in accts
        ],
        "alerts": [_event(e) for e in alerts],
        "activity": [_event(e) for e in events],
        "week": {
            "sent": len(sent_week),
            "on_time": on_time,
            "ai_calls": len(calls),
            "ai_failures": sum(1 for c in calls if not c.ok),
            "input_tokens": sum(c.input_tokens for c in calls),
            "output_tokens": sum(c.output_tokens for c in calls),
            "avg_latency_ms": int(sum(c.latency_ms for c in calls) / len(calls)) if calls else 0,
        },
        "retention": {
            "pending": pending_deletions,
            "recent": [
                {"ref": d.ref, "reason": d.reason, "deleted_ct": fmt_ct(d.deleted_at), "due_ct": fmt_ct(d.due_at),
                 "fields": len(d.fields or [])}
                for d in deletions
            ],
        },
    }


def _event(e: Event) -> dict:
    return {"id": e.id, "kind": e.kind, "level": e.level, "detail": e.detail, "resolved": e.resolved,
            "created_ct": fmt_ct(e.created_at), "account_id": e.account_id}


@router.post("/jobs/retention")
def run_retention_now(admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    result = run_retention(db)
    db.commit()
    return result
