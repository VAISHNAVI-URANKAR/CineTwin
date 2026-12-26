"""
Authentication & rate-limiting helpers:
- Secure password hashing via Werkzeug (scrypt)
- Signed timed tokens via itsdangerous with per-token `jti`
- Server-side token revocation table (`revoked_tokens`) so logout immediately
  invalidates both HttpOnly cookies and Bearer tokens
- Lightweight in-memory sliding-window rate limiter for auth & sync endpoints
"""

from collections import deque
from datetime import datetime, timezone
from functools import wraps
import secrets
import threading
import time
from typing import Optional

from flask import g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import execute, is_postgres, query_one

_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = {}


def check_rate_limit(bucket_key: str, max_calls: int, window_seconds: int) -> tuple[bool, int]:
    """Return (allowed, retry_after_seconds)."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _RATE_LOCK:
        dq = _RATE_BUCKETS.setdefault(bucket_key, deque())
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= max_calls:
            retry_after = max(1, int(window_seconds - (now - dq[0])))
            return False, retry_after
        dq.append(now)
        return True, 0


def reset_rate_limit(bucket_key: str) -> None:
    with _RATE_LOCK:
        _RATE_BUCKETS.pop(bucket_key, None)


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="scrypt")


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(Config.SECRET_KEY, salt="cinetwin-auth-v2")


def create_auth_token(user_id: int) -> str:
    jti = secrets.token_hex(16)
    return _serializer().dumps({"uid": user_id, "jti": jti})


def _is_token_revoked(jti: str) -> bool:
    if not jti:
        return True
    row = query_one("SELECT jti FROM revoked_tokens WHERE jti = ?", (jti,))
    return row is not None


def _prune_expired_revocations() -> None:
    if is_postgres():
        execute("DELETE FROM revoked_tokens WHERE expires_at < NOW()")
    else:
        execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (int(time.time()),))


def decode_auth_payload(token: str) -> Optional[dict]:
    if not token:
        return None
    try:
        payload = _serializer().loads(token, max_age=Config.TOKEN_MAX_AGE_SECONDS)
        uid = int(payload.get("uid"))
        jti = str(payload.get("jti") or "")
        if not jti or _is_token_revoked(jti):
            return None
        return {"uid": uid, "jti": jti}
    except (BadSignature, SignatureExpired, ValueError, TypeError):
        return None


def decode_auth_token(token: str) -> Optional[int]:
    payload = decode_auth_payload(token)
    return payload["uid"] if payload else None


def revoke_auth_token(token: Optional[str]) -> None:
    if not token:
        return
    payload = decode_auth_payload(token)
    if not payload:
        return
    jti = payload["jti"]
    exp_ts = int(time.time()) + Config.TOKEN_MAX_AGE_SECONDS
    if is_postgres():
        exp_val = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        execute(
            "INSERT INTO revoked_tokens (jti, expires_at) VALUES (?, ?) ON CONFLICT (jti) DO NOTHING",
            (jti, exp_val),
        )
    else:
        execute(
            "INSERT OR IGNORE INTO revoked_tokens (jti, expires_at) VALUES (?, ?)",
            (jti, exp_ts),
        )
    _prune_expired_revocations()


def extract_token_from_request() -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(Config.SESSION_COOKIE_NAME)
    if cookie_token:
        return cookie_token
    return None


def get_current_user() -> Optional[dict]:
    if hasattr(g, "_current_user"):
        return g._current_user
    token = extract_token_from_request()
    uid = decode_auth_token(token) if token else None
    if uid is None:
        g._current_user = None
        return None
    user = query_one("SELECT * FROM users WHERE id = ?", (uid,))
    g._current_user = user
    return user


def attach_auth_cookie(response, token: str):
    response.set_cookie(
        Config.SESSION_COOKIE_NAME,
        token,
        max_age=Config.TOKEN_MAX_AGE_SECONDS,
        httponly=True,
        samesite="Lax",
        secure=Config.COOKIE_SECURE,
        path="/",
    )
    return response


def clear_auth_cookie(response):
    response.delete_cookie(Config.SESSION_COOKIE_NAME, path="/")
    return response


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please sign in."}), 401
        return fn(*args, **kwargs)
    return wrapper
