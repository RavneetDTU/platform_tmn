from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuthCode
from app.security import generate_otp, hash_secret, otp_matches
from app.services.mail import get_mail_sender

logger = logging.getLogger("tmn")


def normalize_target(email: Optional[str], phone: Optional[str]) -> str:
    if email:
        return email.strip().lower()
    if phone:
        return phone.strip()
    raise ValueError("email or phone required")


def issue_otp(db: Session, target: str) -> None:
    code = generate_otp()
    now = datetime.now(timezone.utc)
    row = AuthCode(
        target=target,
        code_hash=hash_secret(code),
        expires_at=now + timedelta(minutes=settings.otp_ttl_minutes),
    )
    db.add(row)
    db.flush()
    logger.info("otp issued auth_code_id=%s", row.id)

    sender = get_mail_sender()
    if "@" in target:
        sender.send(
            to=target,
            subject="Your TMN sign-in code",
            body="Your TMN sign-in code is: {0}\nIt expires in {1} minutes.\n".format(
                code, settings.otp_ttl_minutes
            ),
        )
    else:
        # Phone OTP delivery is not wired yet; console sender still records the send.
        sender.send(
            to=target,
            subject="Your TMN sign-in code",
            body="Your TMN sign-in code is: {0}\nIt expires in {1} minutes.\n".format(
                code, settings.otp_ttl_minutes
            ),
        )


def verify_otp(db: Session, target: str, code: str) -> bool:
    now = datetime.now(timezone.utc)
    row = db.execute(
        select(AuthCode)
        .where(
            AuthCode.target == target,
            AuthCode.used_at.is_(None),
            AuthCode.expires_at > now,
        )
        .order_by(AuthCode.expires_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if row is None:
        logger.info("otp verify failed no active code")
        return False
    if not otp_matches(code, row.code_hash):
        logger.info("otp verify failed auth_code_id=%s", row.id)
        return False
    row.used_at = now
    db.flush()
    logger.info("otp verified auth_code_id=%s", row.id)
    return True
