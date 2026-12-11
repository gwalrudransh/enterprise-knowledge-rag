"""Authentication: signed JWTs carry the caller's identity and roles.

auth_mode=jwt  : every request needs a valid bearer token; X-User-Roles is ignored.
auth_mode=dev  : a valid bearer token is honoured, otherwise roles come from X-User-Roles
                 (local demo and tests only, never expose this mode).
Passwords are stored as scrypt hashes; login attempts are rate limited per email.
"""
import hashlib
import hmac
import json
import os
import time
from pathlib import Path

import jwt
from fastapi import HTTPException

from app.config import settings

_DUMMY = None


def hash_password(password: str, salt: bytes | None = None) -> dict:
    salt = salt or os.urandom(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return {"salt": salt.hex(), "hash": h.hex()}


def _check(password: str, rec: dict) -> bool:
    h = hashlib.scrypt(password.encode(), salt=bytes.fromhex(rec["salt"]), n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(h.hex(), rec["hash"])


def load_users() -> dict:
    p = Path(settings.users_file)
    return json.loads(p.read_text()) if p.is_file() else {}


def save_user(email: str, password: str, roles: list[str]) -> None:
    users = load_users()
    users[email.lower()] = {**hash_password(password), "roles": roles}
    p = Path(settings.users_file)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(users, indent=2))


_fails: dict[str, list[float]] = {}
MAX_FAILS, WINDOW = 5, 300


def authenticate(email: str, password: str) -> dict | None:
    """Return {email, roles} on success. Rate limited; unknown users cost the same as wrong passwords."""
    global _DUMMY
    key, now = email.lower().strip(), time.time()
    recent = [t for t in _fails.get(key, []) if now - t < WINDOW]
    if len(recent) >= MAX_FAILS:
        raise HTTPException(429, "too many attempts, try again later")
    rec = load_users().get(key)
    if rec is None:
        _DUMMY = _DUMMY or hash_password("x")
        _check(password, _DUMMY)
        ok = False
    else:
        ok = _check(password, rec)
    if not ok:
        _fails[key] = recent + [now]
        return None
    _fails.pop(key, None)
    return {"email": key, "roles": rec["roles"]}


def issue_token(email: str, roles: list[str]) -> str:
    if not settings.jwt_secret:
        raise HTTPException(503, "jwt_secret is not configured")
    now = int(time.time())
    return jwt.encode({"sub": email, "roles": roles, "iss": settings.jwt_issuer, "iat": now,
                       "exp": now + settings.jwt_ttl_minutes * 60}, settings.jwt_secret, algorithm="HS256")


def verify_token(token: str) -> dict:
    if not settings.jwt_secret:
        raise HTTPException(503, "jwt_secret is not configured")
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], issuer=settings.jwt_issuer,
                          options={"require": ["exp", "iss", "sub"]})
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "invalid token")
