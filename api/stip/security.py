"""Session cookies, magic-link tokens and signed links in emails.

SESSION_SECRET is shared with the other products on the host, so every salt is namespaced "stip:".
A Cull cookie can never validate as a Stip session.
"""

from __future__ import annotations

import hashlib
import hmac
import re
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


def stripe_ref(account_id: int) -> str:
    """client_reference_id for a checkout tied to this account: stip_<id>_<mac>. Stripe allows only letters,
    digits, '-' and '_' (so no itsdangerous token). The mac stops a hand-typed stip_<n> on the public payment
    link from attaching someone else's payment (and welcome email) to account n."""
    mac = hmac.new(get_settings().session_secret.encode(), f"stip:stripe-ref:{account_id}".encode(), hashlib.sha256)
    return f"stip_{account_id}_{mac.hexdigest()[:16]}"


def read_stripe_ref(ref: str | None) -> tuple[int, bool] | None:
    """(account id, signed?) for a stip_<id>[_<mac>] ref, or None when it isn't one of ours or the mac is wrong."""
    m = re.fullmatch(r"stip_(\d{1,12})(?:_([0-9a-f]{16}))?", ref or "")
    if not m:
        return None
    account_id = int(m.group(1))
    if m.group(2) is None:
        return account_id, False
    return (account_id, True) if hmac.compare_digest(stripe_ref(account_id), ref or "") else None


def sign_link(purpose: str, account_id: int) -> str:
    return _serializer(f"link:{purpose}").dumps({"a": account_id})


def read_link(purpose: str, token: str) -> int | None:
    s = get_settings()
    try:
        data = _serializer(f"link:{purpose}").loads(token, max_age=s.email_link_days * 86400)
    except (BadSignature, SignatureExpired):
        return None
    return int(data["a"])
