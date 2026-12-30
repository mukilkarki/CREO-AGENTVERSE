import hashlib
import secrets
import time
from collections import defaultdict, deque
from datetime import timedelta
from threading import Lock

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import Cookie, Depends, Response
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .errors import ApiError
from .models import User, UserSession, now

COOKIE = "av_session"
_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("timing-equaliser-not-a-real-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
        return password_hash is not None
    except (Argon2Error, InvalidHashError):
        return False


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db: Session, user: User, response: Response) -> None:
    settings = get_settings()
    token = secrets.token_urlsafe(32)
    ttl = timedelta(hours=settings.session_ttl_hours)
    db.add(UserSession(token_hash=_digest(token), user_id=user.id, expires_at=now() + ttl))
    response.set_cookie(COOKIE, token, max_age=int(ttl.total_seconds()), httponly=True,
                        secure=settings.cookie_secure, samesite="lax", path="/")


def end_session(db: Session, token: str | None, response: Response) -> None:
    if token and (row := db.get(UserSession, _digest(token))):
        db.delete(row)
    response.delete_cookie(COOKIE, path="/")


def current_user(db: Session = Depends(get_db),
                 token: str | None = Cookie(default=None, alias=COOKIE)) -> User:
    row = db.get(UserSession, _digest(token)) if token else None
    if not row or row.expires_at < now():
        raise ApiError(401, "unauthenticated", "Please sign in.")
    return db.get(User, row.user_id)


class RateLimiter:
    """In-memory sliding window. Correct for one API instance (the free-tier setup)."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit: int, window: int = 60) -> None:
        with self._lock:
            hits, cutoff = self._hits[key], time.monotonic() - window
            while hits and hits[0] < cutoff:
                hits.popleft()
            if len(hits) >= limit:
                raise ApiError(429, "rate_limited", "Too many requests. Wait a minute and try again.")
            hits.append(time.monotonic())

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()
