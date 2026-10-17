"""Passwordless sign-in. The emailed link opens /login?token=... on the site, whose page POSTs the token
here. (A GET would be consumed by mail scanners that prefetch links.)"""

from __future__ import annotations

import re
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import accounts
from ..config import get_settings
from ..db import get_db
from ..deps import client_ip, current_user
from ..log import log
from ..mailer import notice, site
from ..models import LoginToken, User, utcnow
from ..ratelimit import limiter
from ..security import SESSION_COOKIE, hash_token, new_login_token, sign_session

router = APIRouter(prefix="/stip/auth", tags=["auth"])
EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class MagicIn(BaseModel):
    email: str


class VerifyIn(BaseModel):
    token: str


@router.post("/magic")
def magic(body: MagicIn, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    email = body.email.strip().lower()
    if not EMAIL.match(email) or len(email) > 320:
        raise HTTPException(422, "bad_email")
    if not limiter.allow(f"magic-ip:{client_ip(request)}", s.magic_rate_per_hour * 4, 3600) or not limiter.allow(
        f"magic:{email}", s.magic_rate_per_hour, 3600
    ):
        raise HTTPException(429, "too_many_requests")
    user, created = accounts.get_or_create(db, email)
    token, digest = new_login_token()
    db.add(LoginToken(user_id=user.id, token_hash=digest, expires_at=utcnow() + timedelta(minutes=s.magic_link_minutes)))
    notice(
        db, to=user.email, kind="magic_link", subject="Your Stip sign-in link", title="Sign in to Stip",
        preheader="Your sign-in link. It works once.",
        paragraphs=[
            "Use the button below to sign in to your Stip desk.",
            f"The link works once and expires in {s.magic_link_minutes} minutes. If you didn't ask for it, ignore this email.",
        ],
        button=("Sign in", site(f"/login?token={token}")),
        footer_reason="You got this email because someone asked to sign in to Stip with this address.",
        account=user.account,
    )
    db.commit()
    log("auth.magic_sent", user_id=user.id, new=created)
    return {"ok": True}


@router.post("/verify")
def verify(body: VerifyIn, response: Response, db: Session = Depends(get_db)):
    s = get_settings()
    row = db.query(LoginToken).filter(LoginToken.token_hash == hash_token(body.token.strip())).first()
    now = utcnow()
    if not row or row.used_at or row.expires_at < now:
        raise HTTPException(400, "link_expired")
    row.used_at = now
    user = db.get(User, row.user_id)
    if user.email.lower() in s.admin_email_set and user.role != "admin":
        user.role = "admin"
    user.last_login_at = now
    db.commit()
    response.set_cookie(
        SESSION_COOKIE,
        sign_session(user.id, user.session_version),
        max_age=s.session_days * 86400,
        httponly=True,
        secure=s.is_production,
        samesite="lax",
        path="/",
    )
    log("auth.signed_in", user_id=user.id)
    return {"ok": True, "redirect": "/admin" if user.is_admin else "/dashboard"}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok": True}


@router.post("/logout-everywhere")
def logout_everywhere(response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.session_version += 1
    db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok": True}
