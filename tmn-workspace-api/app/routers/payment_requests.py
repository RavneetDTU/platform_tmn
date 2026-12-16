from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.constants import DIGIT_RUN_RE
from app.db import get_db
from app.deps import get_current_user
from app.models import PaymentRequest, User
from app.schemas import PaymentRequestIn, PaymentRequestOut

logger = logging.getLogger("tmn")

router = APIRouter(tags=["payment-requests"])


@router.post("/payment-requests", response_model=PaymentRequestOut)
def create_payment_request(
    body: PaymentRequestIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaymentRequestOut:
    if user.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not approved",
        )
    message = body.message.strip() if body.message else None
    if DIGIT_RUN_RE.search(body.method) or (message and DIGIT_RUN_RE.search(message)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Do not include account or ID numbers",
        )
    row = PaymentRequest(
        user_id=user.id,
        method=body.method.strip(),
        message=message,
        status="new",
    )
    db.add(row)
    db.flush()
    logger.info("payment request created id=%s user_id=%s", row.id, user.id)
    return PaymentRequestOut.model_validate(row)
