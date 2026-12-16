from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Profile, Task, TaskAssignment, TaskBatch, TaskSubmission, User

logger = logging.getLogger("tmn")


class PickedTask(object):
    def __init__(
        self,
        task: Task,
        batch: TaskBatch,
        assignment: TaskAssignment,
        assigned: bool,
    ) -> None:
        self.task = task
        self.batch = batch
        self.assignment = assignment
        self.assigned = assigned


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _languages_for(profile: Profile) -> Sequence[str]:
    langs = []
    if profile.first_language:
        langs.append(profile.first_language)
    for language in profile.other_languages or []:
        if language not in langs:
            langs.append(language)
    if profile.mixes_english and "Mixed" not in langs:
        langs.append("Mixed")
    return langs


def _is_direct(assignment: TaskAssignment) -> bool:
    return (not assignment.open_pool) and assignment.group_filter_json is None


def _lock_stmt(stmt):
    return stmt.limit(1).with_for_update(skip_locked=True, of=TaskAssignment)


def _load(db: Session, assignment: TaskAssignment, assigned: bool) -> Optional[PickedTask]:
    task = db.get(Task, assignment.task_id)
    if task is None or task.status != "open":
        return None
    batch = db.get(TaskBatch, task.batch_id)
    if batch is None:
        return None
    return PickedTask(task=task, batch=batch, assignment=assignment, assigned=assigned)


def pick_next_task(db: Session, user: User) -> Optional[PickedTask]:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=settings.task_assignment_minutes)

    direct_stmt = _lock_stmt(
        select(TaskAssignment)
        .join(Task, Task.id == TaskAssignment.task_id)
        .where(
            TaskAssignment.user_id == user.id,
            TaskAssignment.status == "assigned",
            TaskAssignment.open_pool.is_(False),
            TaskAssignment.group_filter_json.is_(None),
            Task.status == "open",
        )
        .order_by(TaskAssignment.assigned_at.asc().nullsfirst())
    )
    direct = db.execute(direct_stmt).scalar_one_or_none()
    if direct is not None:
        if direct.assigned_at is None:
            direct.assigned_at = now
        db.flush()
        logger.info("task next direct task_id=%s user_id=%s", direct.task_id, user.id)
        return _load(db, direct, assigned=True)

    hold_stmt = _lock_stmt(
        select(TaskAssignment)
        .join(Task, Task.id == TaskAssignment.task_id)
        .where(
            TaskAssignment.user_id == user.id,
            TaskAssignment.status == "assigned",
            TaskAssignment.assigned_at.is_not(None),
            TaskAssignment.assigned_at >= cutoff,
            or_(
                TaskAssignment.open_pool.is_(True),
                TaskAssignment.group_filter_json.is_not(None),
            ),
            Task.status == "open",
        )
        .order_by(TaskAssignment.assigned_at.asc())
    )
    hold = db.execute(hold_stmt).scalar_one_or_none()
    if hold is not None:
        logger.info("task next hold task_id=%s user_id=%s", hold.task_id, user.id)
        return _load(db, hold, assigned=False)

    profile = db.get(Profile, user.id)
    if user.status != "approved" or profile is None:
        logger.info("task next empty user_id=%s", user.id)
        return None

    languages = _languages_for(profile)
    sectors = list(profile.sectors or [])
    skipped_ids = select(TaskAssignment.task_id).where(
        TaskAssignment.user_id == user.id,
        TaskAssignment.status == "skipped",
    )
    submitted_ids = select(TaskSubmission.task_id).where(TaskSubmission.user_id == user.id)
    claimable = or_(
        TaskAssignment.user_id.is_(None),
        TaskAssignment.assigned_at < cutoff,
    )

    if sectors and languages:
        group_stmt = _lock_stmt(
            select(TaskAssignment)
            .join(Task, Task.id == TaskAssignment.task_id)
            .where(
                Task.status == "open",
                TaskAssignment.status == "assigned",
                TaskAssignment.group_filter_json.is_not(None),
                TaskAssignment.group_filter_json["language"].astext.in_(tuple(languages)),
                TaskAssignment.group_filter_json["sector"].astext.in_(tuple(sectors)),
                claimable,
                TaskAssignment.task_id.not_in(skipped_ids),
                TaskAssignment.task_id.not_in(submitted_ids),
            )
            .order_by(TaskAssignment.assigned_at.asc().nullsfirst())
        )
        group_row = db.execute(group_stmt).scalar_one_or_none()
        if group_row is not None:
            group_row.user_id = user.id
            group_row.assigned_at = now
            group_row.status = "assigned"
            db.flush()
            logger.info("task next group task_id=%s user_id=%s", group_row.task_id, user.id)
            return _load(db, group_row, assigned=False)

    if languages:
        pool_stmt = _lock_stmt(
            select(TaskAssignment)
            .join(Task, Task.id == TaskAssignment.task_id)
            .join(TaskBatch, TaskBatch.id == Task.batch_id)
            .where(
                Task.status == "open",
                TaskAssignment.status == "assigned",
                TaskAssignment.open_pool.is_(True),
                TaskBatch.language.in_(tuple(languages)),
                claimable,
                TaskAssignment.task_id.not_in(skipped_ids),
                TaskAssignment.task_id.not_in(submitted_ids),
            )
            .order_by(TaskAssignment.assigned_at.asc().nullsfirst(), Task.created_at.asc())
        )
        pool_row = db.execute(pool_stmt).scalar_one_or_none()
        if pool_row is not None:
            pool_row.user_id = user.id
            pool_row.assigned_at = now
            pool_row.status = "assigned"
            db.flush()
            logger.info("task next pool task_id=%s user_id=%s", pool_row.task_id, user.id)
            return _load(db, pool_row, assigned=False)

    logger.info("task next empty user_id=%s", user.id)
    return None


def assignment_for_user(
    db: Session, task_id: uuid.UUID, user_id: uuid.UUID
) -> Optional[TaskAssignment]:
    return db.execute(
        select(TaskAssignment)
        .where(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == user_id,
            TaskAssignment.status == "assigned",
        )
        .order_by(TaskAssignment.assigned_at.desc().nullslast())
        .limit(1)
    ).scalar_one_or_none()


def hold_expired(assignment: TaskAssignment, now: Optional[datetime] = None) -> bool:
    if _is_direct(assignment):
        return False
    if assignment.assigned_at is None:
        return True
    current = now or datetime.now(timezone.utc)
    cutoff = current - timedelta(minutes=settings.task_assignment_minutes)
    return _aware(assignment.assigned_at) < cutoff
