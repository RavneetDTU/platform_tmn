from __future__ import annotations

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse, Response as FastAPIResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.constants import LANGUAGES
from app.db import get_db
from app.deps import enforce_rate_limit, get_current_user
from app.models import Task, TaskAssignment, TaskBatch, TaskSubmission, User
from app.schemas import OkOut, TaskBatchOut, TaskBodyOut, TaskNextOut, TaskSubmitIn
from app.services import r2
from app.services.tasks import assignment_for_user, hold_expired, pick_next_task

logger = logging.getLogger("tmn")

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _media_url(task: Task) -> Optional[str]:
    if not task.media_key:
        return None
    try:
        return r2.presign_get(task.media_key)
    except Exception:
        logger.info("media url failed task_id=%s", task.id)
        return None


@router.get("/next")
def tasks_next(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FastAPIResponse:
    picked = pick_next_task(db, user)
    if picked is None:
        return FastAPIResponse(status_code=status.HTTP_204_NO_CONTENT)
    body = TaskNextOut(
        task=TaskBodyOut(
            id=picked.task.id,
            source_text=picked.task.source_text,
            media_key=picked.task.media_key,
            media_url=_media_url(picked.task),
            status=picked.task.status,
        ),
        batch=TaskBatchOut(
            id=picked.batch.id,
            name=picked.batch.name,
            task_type=picked.batch.task_type,
            sector=picked.batch.sector,
            language=picked.batch.language,
            instructions=picked.batch.instructions,
            answers_needed=picked.batch.answers_needed,
            due_date=picked.batch.due_date,
        ),
        assigned=picked.assigned,
    )
    return JSONResponse(content=body.model_dump(mode="json"))


@router.post("/{task_id}/submit", response_model=OkOut)
def tasks_submit(
    task_id: uuid.UUID,
    body: TaskSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OkOut:
    if body.language not in LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid language")
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.status == "done":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Task already done")
    assignment = assignment_for_user(db, task.id, user.id)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Task is not assigned to you"
        )
    if hold_expired(assignment):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assignment expired")
    enforce_rate_limit(db, user.id)
    db.add(
        TaskSubmission(
            task_id=task.id,
            user_id=user.id,
            output_text=body.output_text,
            language=body.language,
            status="new",
        )
    )
    assignment.status = "submitted"
    db.flush()
    batch = db.get(TaskBatch, task.batch_id)
    needed = batch.answers_needed if batch is not None else 1
    count = db.scalar(
        select(func.count()).select_from(TaskSubmission).where(TaskSubmission.task_id == task.id)
    ) or 0
    if int(count) >= needed:
        task.status = "done"
        db.flush()
    logger.info("task submitted task_id=%s user_id=%s", task.id, user.id)
    return OkOut(ok=True)


@router.post("/{task_id}/skip", response_model=OkOut)
def tasks_skip(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OkOut:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    assignment = assignment_for_user(db, task.id, user.id)
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Task is not assigned to you"
        )
    was_pool = assignment.open_pool or assignment.group_filter_json is not None
    group_filter = assignment.group_filter_json
    open_pool = assignment.open_pool
    assignment.status = "skipped"
    if was_pool and task.status == "open":
        db.add(
            TaskAssignment(
                task_id=task.id,
                user_id=None,
                group_filter_json=group_filter,
                open_pool=open_pool,
                status="assigned",
                assigned_at=None,
            )
        )
    db.flush()
    logger.info("task skipped task_id=%s user_id=%s", task.id, user.id)
    return OkOut(ok=True)
