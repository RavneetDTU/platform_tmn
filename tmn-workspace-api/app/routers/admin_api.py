from __future__ import annotations

import logging
import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_admin
from app.models import PaymentRequest, User
from app.schemas import PaymentStatusIn, SendToVettingIn, SendToVettingOut
from app.services import admin_data
from app.services.batch_files import BatchError, create_batch

logger = logging.getLogger("tmn")

router = APIRouter(prefix="/admin", tags=["admin"])


async def ingest_batch_form(form, admin: User, db: Session):
    upload = form.get("file")
    if upload is None or not getattr(upload, "filename", None):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is required")
    raw = await upload.read()
    due_raw = str(form.get("due_date") or "").strip()
    due_date: Optional[date] = None
    if due_raw:
        try:
            due_date = date.fromisoformat(due_raw)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid due_date")
    try:
        answers = int(form.get("answers_needed") or 1)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid answers_needed"
        )
    names = []
    getter = getattr(form, "getlist", None)
    if getter:
        names.extend(getter("assign_usernames"))
    single = form.get("assign_usernames")
    if isinstance(single, str):
        names.append(single)
    try:
        batch = create_batch(
            db,
            admin_id=admin.id,
            name=str(form.get("name") or ""),
            task_type=str(form.get("task_type") or ""),
            sector=str(form.get("sector") or ""),
            language=str(form.get("language") or ""),
            instructions=str(form.get("instructions") or ""),
            assign_mode=str(form.get("assign_mode") or ""),
            usernames=[str(name) for name in names if name],
            due_date=due_date,
            answers_needed=answers,
            filename=upload.filename or "tasks.csv",
            file_bytes=raw,
        )
    except BatchError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    task_count = len(batch.tasks) if batch.tasks else 0
    from sqlalchemy import func, select
    from app.models import Task

    task_count = db.scalar(
        select(func.count()).select_from(Task).where(Task.batch_id == batch.id)
    ) or 0
    return {
        "id": str(batch.id),
        "name": batch.name,
        "task_count": int(task_count),
    }


@router.get("/users")
def admin_users(
    language: Optional[str] = None,
    sector: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    province: Optional[str] = None,
    q: Optional[str] = None,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {
        "stats": admin_data.user_stats(db),
        "users": admin_data.list_users(
            db,
            language=language,
            sector=sector,
            status=status_filter,
            province=province,
            q=q,
        ),
    }


@router.post("/users/{user_id}/approve")
def approve_user(
    user_id: uuid.UUID,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user = admin_data.set_user_status(db, user_id, "approved")
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"id": str(user.id), "status": user.status}


@router.post("/users/{user_id}/hold")
def hold_user(
    user_id: uuid.UUID,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    try:
        user = admin_data.set_user_status(db, user_id, "on_hold")
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"id": str(user.id), "status": user.status}


@router.post("/batches")
async def admin_create_batch(
    request: Request,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    form = await request.form()
    return await ingest_batch_form(form, admin, db)


@router.get("/batches")
def admin_batches(
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {"batches": admin_data.list_batches(db)}


@router.get("/submissions")
def admin_submissions(
    source: Optional[str] = None,
    sector: Optional[str] = None,
    task_type: Optional[str] = Query(default=None, alias="type"),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    username: Optional[str] = None,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {
        "submissions": admin_data.list_submissions(
            db,
            source=source,
            sector=sector,
            task_type=task_type,
            status=status_filter,
            username=username,
        )
    }


@router.post("/submissions/send-to-vetting", response_model=SendToVettingOut)
def admin_send(
    body: SendToVettingIn,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> SendToVettingOut:
    try:
        result = admin_data.send_to_vetting(db, body.ids, body.source)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return SendToVettingOut(batch_id=result["batch_id"], count=result["count"])


@router.get("/submissions/export")
def admin_export(
    format: str = Query(..., pattern="^(csv|jsonl)$"),
    source: Optional[str] = None,
    sector: Optional[str] = None,
    task_type: Optional[str] = Query(default=None, alias="type"),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    username: Optional[str] = None,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Response:
    rows = admin_data.list_submissions(
        db,
        source=source,
        sector=sector,
        task_type=task_type,
        status=status_filter,
        username=username,
    )
    body, media, filename = admin_data.render_export(rows, format)
    logger.info("admin export format=%s count=%s", format, len(rows))
    return Response(
        content=body,
        media_type=media,
        headers={"Content-Disposition": 'attachment; filename="{0}"'.format(filename)},
    )


@router.get("/payment-requests")
def admin_payments(
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {"payment_requests": admin_data.list_payment_requests(db)}


@router.patch("/payment-requests/{payment_id}")
def admin_payment_status(
    payment_id: uuid.UUID,
    body: PaymentStatusIn,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    row = db.get(PaymentRequest, payment_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment request not found")
    row.status = body.status
    db.flush()
    logger.info("admin payment status id=%s status=%s", row.id, row.status)
    return {"id": str(row.id), "status": row.status}
