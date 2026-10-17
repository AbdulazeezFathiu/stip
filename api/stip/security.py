"""Session cookies, magic-link tokens and signed links in emails.

SESSION_SECRET is shared with the other products on the host, so every salt is namespaced "stip:".
A Cull cookie can never validate as a Stip session.
"""

from __future__ import annotations

import hashlib
import secrets

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from .config import get_settings

SESSION_COOKIE = "stip_session"


def _serializer(salt: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(get_settings().session_secret, salt=f"stip:{salt}")


def sign_session(user_id: int, version: int) -> str:
    return _serializer("session").dumps({"u": user_id, "v": version})


def read_session(value: str) -> tuple[int, int] | None:
    s = get_settings()
    try:
        data = _serializer("session").loads(value, max_age=s.session_days * 86400)
    except (BadSignature, SignatureExpired):
        return None
    return int(data["u"]), int(data["v"])


def new_login_token() -> tuple[str, str]:
    """(token for the link, sha256 to store)."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_link(purpose: str, account_id: int) -> str:
    return _serializer(f"link:{purpose}").dumps({"a": account_id})


def read_link(purpose: str, token: str) -> int | None:
    s = get_settings()
    try:
        data = _serializer(f"link:{purpose}").loads(token, max_age=s.email_link_days * 86400)
    except (BadSignature, SignatureExpired):
        return None
    return int(data["a"])
