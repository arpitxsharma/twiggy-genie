from __future__ import annotations

import hashlib
import hmac
import secrets
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuthToken, User, utcnow


def new_id(prefix: str = "") -> str:
    uid = uuid.uuid4().hex
    return f"{prefix}{uid}" if prefix else str(uuid.uuid4())


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt_hex, hash_hex = stored_hash.split("$", 2)
        if algo != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def issue_bearer_token(
    db: Session,
    user: User,
    *,
    label: str = "session",
    ttl_hours: int | None = None,
) -> tuple[str, datetime]:
    hours = ttl_hours if ttl_hours is not None else settings.token_ttl_hours
    raw_token = f"twg_{secrets.token_urlsafe(32)}"
    expires_at = utcnow() + timedelta(hours=hours)
    row = AuthToken(
        id=new_id(),
        user_id=user.id,
        token_hash=hash_token(raw_token),
        label=label,
        expires_at=expires_at,
    )
    db.add(row)
    db.commit()
    return raw_token, expires_at


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def resolve_user_by_token(db: Session, raw_token: str | None) -> User | None:
    if not raw_token:
        return None
    token_str = raw_token.strip()
    if len(token_str) < 12 or len(token_str) > 256:
        return None
    hashed = hash_token(token_str)
    row = db.query(AuthToken).filter(AuthToken.token_hash == hashed).first()
    if not row:
        return None
    if row.revoked_at is not None:
        return None
    if _as_utc(row.expires_at) <= utcnow():
        return None
    return db.query(User).filter(User.id == row.user_id).first()


def revoke_token(db: Session, raw_token: str) -> bool:
    hashed = hash_token(raw_token.strip())
    row = db.query(AuthToken).filter(AuthToken.token_hash == hashed).first()
    if not row:
        return False
    row.revoked_at = utcnow()
    db.commit()
    return True


def extract_bearer_token(authorization_header: str | None) -> str | None:
    if not authorization_header:
        return None
    parts = authorization_header.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token if token else None


def generate_confirmation_id() -> str:
    return f"cfm_{secrets.token_urlsafe(18)}"


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._lock = Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit_per_minute: int) -> bool:
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= limit_per_minute:
                return False
            dq.append(now)
            return True


rate_limiter = SlidingWindowRateLimiter()
