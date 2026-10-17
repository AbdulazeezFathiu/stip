"""The appraiser's dashboard API: requests, the paste form, the reply library, settings, billing."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import accounts, billing
from ..db import get_db
from ..deps import current_user
from ..mailer import site
from ..models import Account, LibraryReply, RevisionRequest, User, utcnow
from ..outbound.templates import plain_text
from ..pipeline import OPEN_STATUSES, draft_in_background, intake
from ..redact import describe, redact
from ..retention import delete_request_text
from ..security import read_link
from ..views import account_view, library_view, request_detail_for_appraiser, request_summary
from .inbound import MAX_NOTES_CHARS, MAX_REQUEST_CHARS

router = APIRouter(prefix="/stip", tags=["app"])


def _own(db: Session, user: User, ref: str) -> RevisionRequest:
    req = db.query(RevisionRequest).filter(RevisionRequest.ref == ref, RevisionRequest.account_id == user.account_id).first()
    if not req:
        raise HTTPException(404, "not_found")
    return req


@router.get("/me")
def me(user: User = Depends(current_user)):
    return account_view(user.account, user)


@router.get("/requests")
def list_requests(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(RevisionRequest)
        .filter(RevisionRequest.account_id == user.account_id)
        .order_by(RevisionRequest.received_at.desc())
        .limit(200)
        .all()
    )
    return {"requests": [request_summary(r) for r in rows]}


@router.get("/requests/{ref}")
def get_request(ref: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return request_detail_for_appraiser(_own(db, user, ref))


class PasteIn(BaseModel):
    request: str
    notes: str = ""
    form: str = "Not sure"
    due: str = ""


@router.post("/requests")
def paste_request(body: PasteIn, tasks: BackgroundTasks, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    if not body.request.strip():
        raise HTTPException(422, "request_required")
    if len(body.request) > MAX_REQUEST_CHARS or len(body.notes) > MAX_NOTES_CHARS:
        raise HTTPException(413, "too_long")
    req = intake(db, account=user.account, deliver_to=user.email, source="dashboard", request_text=body.request,
                 notes=body.notes, form_type=body.form, client_due=body.due, first_name=user.first_name)
    db.commit()
    if req.status == "queued":
        tasks.add_task(draft_in_background, req.id)
    return request_detail_for_appraiser(req)


@router.delete("/requests/{ref}")
def delete_request(ref: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Delete the text now, without waiting for the 7 days. An open request is withdrawn."""
    req = _own(db, user, ref)
    if req.status in OPEN_STATUSES + ("held_payment",):
        req.status = "withdrawn"
        req.closed_at = utcnow()
        account = req.account
        if req.is_free and account.free_draft_request_id == req.id:
            account.free_draft_request_id = None
    if not req.text_deleted_at:
        delete_request_text(db, req, reason="deleted_by_appraiser")
    accounts.event(db, "request.deleted_by_appraiser", f"{req.ref} deleted by the appraiser", account_id=req.account_id,
                   request_id=req.id)
    db.commit()
    return request_summary(req)


class SaveIn(BaseModel):
    title: str = ""


@router.post("/requests/{ref}/library")
def save_to_library(ref: str, body: SaveIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Keep the sent reply (text only, identifiers redacted) in the library. The request itself is not kept."""
    req = _own(db, user, ref)
    if req.status != "sent" or req.text_deleted_at or not req.current_draft:
        raise HTTPException(409, "nothing_to_save")
    text = plain_text(req.current_draft)
    body_text = redact(text, known=req.redactions).texts[0]
    lib = LibraryReply(account_id=user.account_id, title=(body.title or f"Reply {req.ref}")[:200], body=body_text,
                       source_ref=req.ref)
    db.add(lib)
    req.saved_to_library = True
    db.commit()
    return library_view(lib)


@router.get("/library")
def list_library(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(LibraryReply)
        .filter(LibraryReply.account_id == user.account_id)
        .order_by(LibraryReply.created_at.desc())
        .all()
    )
    return {"replies": [library_view(r) for r in rows]}


class LibraryIn(BaseModel):
    title: str = ""
    body: str


@router.post("/library")
def add_library(body: LibraryIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Paste a past reply you wrote. Identifiers are redacted on save, and no mapping is kept."""
    if not body.body.strip():
        raise HTTPException(422, "body_required")
    red = redact(body.body[:20_000])
    lib = LibraryReply(account_id=user.account_id, title=(body.title or "Past reply")[:200], body=red.texts[0])
    db.add(lib)
    db.commit()
    out = library_view(lib)
    out["removed_summary"] = describe(red.mapping)
    return out


@router.delete("/library/{lib_id}")
def delete_library(lib_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    lib = db.get(LibraryReply, lib_id)
    if not lib or lib.account_id != user.account_id:
        raise HTTPException(404, "not_found")
    db.delete(lib)
    db.commit()
    return {"ok": True}


class SettingsIn(BaseModel):
    first_name: str | None = None
    standing_notes: str | None = None


@router.put("/settings")
def update_settings(body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.first_name is not None:
        user.first_name = body.first_name.strip()[:100]
    if body.standing_notes is not None:
        user.account.standing_notes = body.standing_notes[:4000]
    db.commit()
    return account_view(user.account, user)


# ---------------------------------------------------------------- billing


@router.post("/billing/checkout")
def start_checkout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        return {"url": billing.checkout_url(db, user.account, user)}
    except billing.BillingError as e:
        raise HTTPException(503, str(e))


@router.post("/billing/portal")
def start_portal(user: User = Depends(current_user)):
    try:
        return {"url": billing.portal_url(user.account)}
    except billing.BillingError as e:
        raise HTTPException(503, str(e))


@router.get("/billing/start")
def checkout_from_email(t: str, db: Session = Depends(get_db)):
    """The 'Become a founding member' button in emails. Signed, so the subscription lands on this account."""
    account_id = read_link("checkout", t)
    account = db.get(Account, account_id) if account_id else None
    if not account:
        return RedirectResponse(site("/login"), status_code=303)
    if account.is_member():
        return RedirectResponse(site("/dashboard"), status_code=303)
    try:
        url = billing.checkout_url(db, account, accounts.owner_of(db, account))
    except billing.BillingError:
        return RedirectResponse(site("/#price"), status_code=303)
    return RedirectResponse(url, status_code=303)


@router.get("/billing/portal-start")
def portal_from_email(t: str, db: Session = Depends(get_db)):
    account_id = read_link("portal", t)
    account = db.get(Account, account_id) if account_id else None
    if not account:
        return RedirectResponse(site("/login"), status_code=303)
    try:
        return RedirectResponse(billing.portal_url(account), status_code=303)
    except billing.BillingError:
        return RedirectResponse(site("/settings"), status_code=303)


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    if len(payload) > 1_000_000:
        raise HTTPException(413, "too_large")
    try:
        event = billing.verify(payload, request.headers.get("stripe-signature"))
    except billing.BillingError as e:
        raise HTTPException(400, str(e))
    outcome = billing.handle_event(db, event)
    db.commit()
    return {"ok": True, "outcome": outcome}
