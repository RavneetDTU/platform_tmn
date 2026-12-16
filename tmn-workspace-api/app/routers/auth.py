from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import RefreshToken, User
from app.schemas import (
    AuthRefreshIn,
    AuthRefreshOut,
    AuthStartIn,
    AuthStartOut,
    AuthVerifyIn,
    AuthVerifyOut,
    UserOut,
)
from app.security import (
    create_access_token,
    create_refresh_token_value,
    hash_secret,
)
from app.services.otp import issue_otp, normalize_target, verify_otp

logger = logging.getLogger("tmn")

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/start", response_model=AuthStartOut)
def auth_start(body: AuthStartIn, db: Session = Depends(get_db)) -> AuthStartOut:
    target = normalize_target(body.email, body.phone)
    issue_otp(db, target)
    logger.info("auth start accepted")
    return AuthStartOut(sent=True)


@router.post("/verify", response_model=AuthVerifyOut)
def auth_verify(body: AuthVerifyIn, db: Session = Depends(get_db)) -> AuthVerifyOut:
    target = normalize_target(body.email, body.phone)
    if not verify_otp(db, target, body.code):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired code"
        )

    user: Optional[User]
    if body.email:
        user = db.execute(select(User).where(User.email == target)).scalar_one_or_none()
        if user is None:
            user = User(email=target, role="contributor", status="under_review")
            db.add(user)
            db.flush()
            logger.info("user created user_id=%s", user.id)
    else:
        user = db.execute(select(User).where(User.phone == target)).scalar_one_or_none()
        if user is None:
            user = User(phone=target, role="contributor", status="under_review")
            db.add(user)
            db.flush()
            logger.info("user created user_id=%s", user.id)

    refresh_value = create_refresh_token_value()
    now = datetime.now(timezone.utc)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_secret(refresh_value),
            expires_at=now + timedelta(days=settings.refresh_token_days),
        )
    )
    db.flush()
    access = create_access_token(user.id)
    logger.info("auth verify ok user_id=%s", user.id)
    return AuthVerifyOut(
        access_token=access,
        refresh_token=refresh_value,
        user=UserOut.model_validate(user),
    )


@router.post("/refresh", response_model=AuthRefreshOut)
def auth_refresh(body: AuthRefreshIn, db: Session = Depends(get_db)) -> AuthRefreshOut:
    now = datetime.now(timezone.utc)
    token_hash = hash_secret(body.refresh_token)
    row = db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )
    access = create_access_token(row.user_id)
    logger.info("auth refresh ok user_id=%s", row.user_id)
    return AuthRefreshOut(access_token=access)
