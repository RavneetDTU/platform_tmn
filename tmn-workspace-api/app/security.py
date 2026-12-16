from __future__ import annotations

import hashlib
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

from app.config import settings

logger = logging.getLogger("tmn")

ALGORITHM = "HS256"


def hash_secret(value: str) -> str:
    return hashlib.sha256(
        "{0}:{1}".format(settings.jwt_secret, value).encode("utf-8")
    ).hexdigest()


def generate_otp() -> str:
    return "{0:06d}".format(secrets.randbelow(1000000))


def debug_otp_code() -> Optional[str]:
    if settings.otp_debug_code:
        return settings.otp_debug_code
    if settings.test_mode:
        return "123456"
    return None


def otp_matches(code: str, stored_hash: str) -> bool:
    debug = debug_otp_code()
    if debug and code == debug:
        return True
    return hash_secret(code) == stored_hash


def create_access_token(user_id: uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(
            (now + timedelta(minutes=settings.access_token_minutes)).timestamp()
        ),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def create_refresh_token_value() -> str:
    return secrets.token_urlsafe(48)


def create_admin_session_token() -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "admin",
        "type": "admin_session",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=12)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def admin_session_ok(token: str) -> bool:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        logger.info("admin session rejected")
        return False
    return payload.get("type") == "admin_session"


def decode_access_token(token: str) -> uuid.UUID:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        logger.info("access token rejected")
        raise ValueError("invalid token")
    if payload.get("type") != "access":
        raise ValueError("invalid token")
    try:
        return uuid.UUID(str(payload.get("sub")))
    except (TypeError, ValueError):
        raise ValueError("invalid token")
