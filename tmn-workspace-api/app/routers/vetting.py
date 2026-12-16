from __future__ import annotations

import logging
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.schemas import VettingCallbackIn
from app.services import admin_data

logger = logging.getLogger("tmn")

router = APIRouter(prefix="/vetting", tags=["vetting"])


def _secret_matches(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    return secrets.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


@router.post("/callback")
def vetting_callback(
    body: VettingCallbackIn,
    x_vetting_secret: str = Header(default="", alias="X-Vetting-Secret"),
    db: Session = Depends(get_db),
) -> dict:
    expected = settings.vetting_callback_secret or ""
    if not expected or not _secret_matches(x_vetting_secret, expected):
        logger.info("vetting callback rejected")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid vetting secret")
    try:
        count = admin_data.apply_vetting_callback(
            db,
            body.batch_id,
            [item.model_dump() for item in body.items],
        )
    except LookupError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Submission not found for this batch",
        )
    return {"ok": True, "count": count}
