from __future__ import annotations

import re
import secrets

from sqlalchemy import func
from sqlalchemy.orm import Session

from .config import get_settings
from .models import Account, Event, User

_ALPHA = "abcdefghjkmnpqrstuvwxyz23456789"


def _localpart(db: Session, seed: str) -> str:
    base = re.sub(r"[^a-z]", "", (seed or "").lower())[:12] or "desk"
    for _ in range(50):
        candidate = f"{base}-{''.join(secrets.choice(_ALPHA) for _ in range(3))}"
        if candidate in get_settings().shared_localparts:
            continue
        if not db.query(Account).filter(Account.inbound_localpart == candidate).first():
            return candidate
    raise RuntimeError("could not allocate an inbound address")


def find_user(db: Session, email: str) -> User | None:
    return db.query(User).filter(func.lower(User.email) == email.strip().lower()).first()


def get_or_create(db: Session, email: str, first_name: str = "") -> tuple[User, bool]:
    email = email.strip().lower()
    user = find_user(db, email)
    if user:
        if first_name and not user.first_name:
            user.first_name = first_name
        return user, False
    seed = first_name or email.split("@")[0]
    account = Account(name=email.split("@")[1] if "@" in email else "", inbound_localpart=_localpart(db, seed))
    db.add(account)
    db.flush()
    role = "admin" if email in get_settings().admin_email_set else "owner"
    user = User(account_id=account.id, email=email, first_name=first_name, role=role)
    db.add(user)
    db.flush()
    event(db, "account.created", "New account", account_id=account.id)
    return user, True


def owner_of(db: Session, account: Account) -> User:
    return db.query(User).filter(User.account_id == account.id).order_by(User.id).first()


def event(db: Session, kind: str, detail: str = "", *, level: str = "info", account_id: int | None = None,
          request_id: int | None = None) -> Event:
    e = Event(kind=kind, detail=detail[:300], level=level, account_id=account_id, request_id=request_id)
    db.add(e)
    db.flush()
    return e
