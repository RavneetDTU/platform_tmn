from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import settings
from app.deps import get_current_user
from app.models import User
from app.schemas import PresignIn, PresignOut
from app.services import r2

logger = logging.getLogger("tmn")

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/presign", response_model=PresignOut)
def presign_upload(
    body: PresignIn,
    user: User = Depends(get_current_user),
) -> PresignOut:
    try:
        meta = r2.validate_upload(body.content_type, body.size)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not settings.r2_configured() and not settings.test_mode:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Uploads are not configured",
        )

    key = "uploads/{0}/{1}{2}".format(user.id, uuid.uuid4(), meta["ext"])
    try:
        upload_url = r2.presign_put(key, body.content_type)
    except Exception:
        logger.info("presign failed user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not create upload URL",
        )
    logger.info("presign ok user_id=%s", user.id)
    return PresignOut(upload_url=upload_url, key=key)
