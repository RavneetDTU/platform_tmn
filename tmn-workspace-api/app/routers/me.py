from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.constants import (
    FIRST_LANGUAGES,
    PROFILE_OTHER_LANGUAGES,
    PROVINCES,
    SECTORS,
    USERNAME_RE,
    WORK_OPTIONS,
    WRITING_LEVELS,
)
from app.db import get_db
from app.deps import get_current_user
from app.models import (
    Chat,
    ChatItem,
    Profile,
    Task,
    TaskAssignment,
    TaskBatch,
    TaskSubmission,
    User,
)
from app.schemas import MeOut, MeStatsOut, ProfileIn, ProfileOut, UserOut
from app.services.tasks import _languages_for

logger = logging.getLogger("tmn")

router = APIRouter(tags=["me"])


def _me(user: User, db: Session) -> MeOut:
    profile = db.get(Profile, user.id)
    return MeOut(
        user=UserOut.model_validate(user),
        profile=ProfileOut.model_validate(profile) if profile else None,
    )


def _validate_profile(body: ProfileIn) -> str:
    username = body.username.strip().lower()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username must match ^[a-z0-9_]{3,20}$",
        )
    display_name = body.display_name.strip()
    if not display_name or len(display_name) > 80:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Display name is required"
        )
    if body.province not in PROVINCES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid province"
        )
    if body.first_language not in FIRST_LANGUAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid first language"
        )
    if body.writing_level not in WRITING_LEVELS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid writing level"
        )
    if not body.sectors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Select at least one sector"
        )
    for sector in body.sectors:
        if sector not in SECTORS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sector"
            )
    for language in body.other_languages:
        if language not in PROFILE_OTHER_LANGUAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid other language"
            )
    if body.work is not None and body.work not in WORK_OPTIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid work"
        )
    if body.age_confirmed is not True:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="age_confirmed must be true"
        )
    if body.terms_accepted is not True:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Terms must be accepted"
        )
    return username


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MeOut:
    return _me(user, db)


@router.put("/me/profile", response_model=MeOut)
def put_profile(
    body: ProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeOut:
    username = _validate_profile(body)
    taken = db.execute(
        select(User.id).where(User.username == username, User.id != user.id)
    ).scalar_one_or_none()
    if taken is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Username is already taken"
        )
    user.username = username
    now = datetime.now(timezone.utc)
    profile = db.get(Profile, user.id)
    dialect = body.dialect.strip() if body.dialect else None
    if profile is None:
        profile = Profile(
            user_id=user.id,
            display_name=body.display_name.strip(),
            province=body.province,
            first_language=body.first_language,
            writing_level=body.writing_level,
            dialect=dialect or None,
            mixes_english=body.mixes_english,
            other_languages=list(body.other_languages),
            sectors=list(body.sectors),
            work=body.work,
            age_confirmed=True,
            terms_accepted_at=now,
        )
        db.add(profile)
    else:
        profile.display_name = body.display_name.strip()
        profile.province = body.province
        profile.first_language = body.first_language
        profile.writing_level = body.writing_level
        profile.dialect = dialect or None
        profile.mixes_english = body.mixes_english
        profile.other_languages = list(body.other_languages)
        profile.sectors = list(body.sectors)
        profile.work = body.work
        profile.age_confirmed = True
        if profile.terms_accepted_at is None:
            profile.terms_accepted_at = now
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Username is already taken"
        )
    logger.info("profile saved user_id=%s", user.id)
    return _me(user, db)


@router.get("/me/stats", response_model=MeStatsOut)
def me_stats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeStatsOut:
    now = datetime.now(timezone.utc)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff = now - timedelta(minutes=settings.task_assignment_minutes)

    done_today = db.scalar(
        select(func.count())
        .select_from(TaskSubmission)
        .where(TaskSubmission.user_id == user.id, TaskSubmission.created_at >= midnight)
    ) or 0
    chat_done_today = db.scalar(
        select(func.count())
        .select_from(ChatItem)
        .join(Chat, Chat.id == ChatItem.chat_id)
        .where(
            Chat.user_id == user.id,
            Chat.submitted_at.is_not(None),
            Chat.submitted_at >= midnight,
            ChatItem.skipped.is_(False),
        )
    ) or 0

    approved_tasks = db.scalar(
        select(func.count())
        .select_from(TaskSubmission)
        .where(TaskSubmission.user_id == user.id, TaskSubmission.status == "vetted")
    ) or 0
    approved_chats = db.scalar(
        select(func.count())
        .select_from(ChatItem)
        .join(Chat, Chat.id == ChatItem.chat_id)
        .where(Chat.user_id == user.id, ChatItem.status == "vetted")
    ) or 0

    assigned_count = db.scalar(
        select(func.count())
        .select_from(TaskAssignment)
        .join(Task, Task.id == TaskAssignment.task_id)
        .where(
            TaskAssignment.user_id == user.id,
            TaskAssignment.status == "assigned",
            TaskAssignment.open_pool.is_(False),
            TaskAssignment.group_filter_json.is_(None),
            Task.status == "open",
        )
    ) or 0

    open_pool_count = 0
    profile = db.get(Profile, user.id)
    if profile is not None and user.status == "approved":
        languages = _languages_for(profile)
        if languages:
            open_pool_count = db.scalar(
                select(func.count())
                .select_from(TaskAssignment)
                .join(Task, Task.id == TaskAssignment.task_id)
                .join(TaskBatch, TaskBatch.id == Task.batch_id)
                .where(
                    Task.status == "open",
                    TaskAssignment.status == "assigned",
                    TaskAssignment.open_pool.is_(True),
                    TaskBatch.language.in_(tuple(languages)),
                    or_(
                        TaskAssignment.user_id.is_(None),
                        TaskAssignment.assigned_at < cutoff,
                    ),
                )
            ) or 0

    waiting_tasks = db.scalar(
        select(func.count())
        .select_from(TaskSubmission)
        .where(
            TaskSubmission.user_id == user.id,
            TaskSubmission.status.in_(("new", "sent_to_vetting")),
        )
    ) or 0
    waiting_chats = db.scalar(
        select(func.count())
        .select_from(ChatItem)
        .join(Chat, Chat.id == ChatItem.chat_id)
        .where(
            Chat.user_id == user.id,
            Chat.submitted_at.is_not(None),
            ChatItem.skipped.is_(False),
            ChatItem.status.in_(("new", "sent_to_vetting")),
        )
    ) or 0

    stats = MeStatsOut(
        done_today=int(done_today) + int(chat_done_today),
        approved_total=int(approved_tasks) + int(approved_chats),
        assigned_count=int(assigned_count),
        open_pool_count=int(open_pool_count),
        waiting_review=int(waiting_tasks) + int(waiting_chats),
    )
    logger.info(
        "stats user_id=%s done_today=%s waiting_review=%s",
        user.id,
        stats.done_today,
        stats.waiting_review,
    )
    return stats
