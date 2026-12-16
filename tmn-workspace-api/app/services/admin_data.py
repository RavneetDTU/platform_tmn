from __future__ import annotations

import csv
import io
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    Chat,
    ChatItem,
    PaymentRequest,
    Profile,
    Task,
    TaskAssignment,
    TaskBatch,
    TaskSubmission,
    User,
)
from app.services.vetting import VettingDeliveryError, deliver_jsonl

logger = logging.getLogger("tmn")

EXPORT_KEYS = (
    "id",
    "source",
    "username",
    "sector",
    "task_type",
    "language",
    "source_text",
    "output_text",
    "status",
    "vetting_score",
    "province",
    "first_language",
    "writing_level",
    "dialect",
    "mixes_english",
    "other_languages",
    "sectors",
    "work",
    "chat_type",
    "kind",
    "media_key",
)


def _contributor_count(db: Session, status: Optional[str] = None) -> int:
    stmt = select(func.count(User.id)).where(User.role == "contributor")
    if status:
        stmt = stmt.where(User.status == status)
    return int(db.scalar(stmt) or 0)


def user_stats(db: Session) -> Dict[str, int]:
    all_users = _contributor_count(db)
    under_review = _contributor_count(db, "under_review")
    approved = _contributor_count(db, "approved")
    since = datetime.now(timezone.utc) - timedelta(days=7)
    task_ids = set(
        db.scalars(
            select(TaskSubmission.user_id).where(TaskSubmission.created_at >= since)
        ).all()
    )
    chat_ids = set(
        db.scalars(
            select(Chat.user_id).where(
                Chat.submitted_at.is_not(None),
                Chat.submitted_at >= since,
            )
        ).all()
    )
    return {
        "all_users": int(all_users),
        "under_review": int(under_review),
        "approved": int(approved),
        "active_this_week": len(task_ids.union(chat_ids)),
    }


def list_users(
    db: Session,
    *,
    language: Optional[str] = None,
    sector: Optional[str] = None,
    status: Optional[str] = None,
    province: Optional[str] = None,
    q: Optional[str] = None,
) -> List[dict]:
    stmt = (
        select(User, Profile)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(User.role == "contributor")
    )
    if status:
        stmt = stmt.where(User.status == status)
    if language:
        stmt = stmt.where(Profile.first_language == language)
    if province:
        stmt = stmt.where(Profile.province == province)
    if sector:
        stmt = stmt.where(Profile.sectors.contains([sector]))
    if q:
        needle = "%{0}%".format(q.strip().lstrip("@").lower())
        stmt = stmt.where(
            or_(
                func.lower(User.username).like(needle),
                func.lower(User.email).like(needle),
                func.lower(Profile.display_name).like(needle),
            )
        )
    stmt = stmt.order_by(User.created_at.desc()).limit(200)
    rows = db.execute(stmt).all()
    user_ids = [user.id for user, _profile in rows]
    approved_counts = _approved_counts(db, user_ids)
    payload = []
    for user, profile in rows:
        payload.append(
            {
                "id": str(user.id),
                "email": user.email,
                "phone": user.phone,
                "username": user.username,
                "role": user.role,
                "status": user.status,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "display_name": profile.display_name if profile else None,
                "province": profile.province if profile else None,
                "first_language": profile.first_language if profile else None,
                "writing_level": profile.writing_level if profile else None,
                "dialect": profile.dialect if profile else None,
                "mixes_english": profile.mixes_english if profile else None,
                "other_languages": list(profile.other_languages or []) if profile else [],
                "sectors": list(profile.sectors or []) if profile else [],
                "work": profile.work if profile else None,
                "approved_items": approved_counts.get(user.id, 0),
            }
        )
    logger.info("admin users listed count=%s", len(payload))
    return payload


def _approved_counts(db: Session, user_ids: Iterable[uuid.UUID]) -> Dict[uuid.UUID, int]:
    ids = list(user_ids)
    if not ids:
        return {}
    counts: Dict[uuid.UUID, int] = {}
    task_rows = db.execute(
        select(TaskSubmission.user_id, func.count())
        .where(TaskSubmission.user_id.in_(ids), TaskSubmission.status == "vetted")
        .group_by(TaskSubmission.user_id)
    ).all()
    for user_id, count in task_rows:
        counts[user_id] = counts.get(user_id, 0) + int(count)
    chat_rows = db.execute(
        select(Chat.user_id, func.count())
        .join(ChatItem, ChatItem.chat_id == Chat.id)
        .where(Chat.user_id.in_(ids), ChatItem.status == "vetted")
        .group_by(Chat.user_id)
    ).all()
    for user_id, count in chat_rows:
        counts[user_id] = counts.get(user_id, 0) + int(count)
    return counts


def set_user_status(db: Session, user_id: uuid.UUID, status: str) -> User:
    user = db.get(User, user_id)
    if user is None or user.role != "contributor":
        raise LookupError("User not found")
    user.status = status
    db.flush()
    logger.info("admin user status user_id=%s status=%s", user.id, status)
    return user


def list_batches(db: Session) -> List[dict]:
    batches = db.execute(select(TaskBatch).order_by(TaskBatch.created_at.desc()).limit(50)).scalars().all()
    payload = []
    for batch in batches:
        task_count = db.scalar(
            select(func.count()).select_from(Task).where(Task.batch_id == batch.id)
        ) or 0
        done_count = db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.batch_id == batch.id, Task.status == "done")
        ) or 0
        assigned_to = _batch_assignment_label(db, batch.id)
        payload.append(
            {
                "id": str(batch.id),
                "name": batch.name,
                "task_type": batch.task_type,
                "sector": batch.sector,
                "language": batch.language,
                "instructions": batch.instructions,
                "answers_needed": batch.answers_needed,
                "due_date": batch.due_date.isoformat() if batch.due_date else None,
                "created_at": batch.created_at.isoformat() if batch.created_at else None,
                "task_count": int(task_count),
                "done_count": int(done_count),
                "assigned_to": assigned_to,
            }
        )
    logger.info("admin batches listed count=%s", len(payload))
    return payload


def _batch_assignment_label(db: Session, batch_id: uuid.UUID) -> str:
    rows = db.execute(
        select(TaskAssignment, User.username)
        .join(Task, Task.id == TaskAssignment.task_id)
        .outerjoin(User, User.id == TaskAssignment.user_id)
        .where(Task.batch_id == batch_id)
        .limit(20)
    ).all()
    if not rows:
        return ""
    if any(assignment.open_pool for assignment, _username in rows):
        return "Open pool"
    if any(assignment.group_filter_json for assignment, _username in rows):
        sample = next(assignment.group_filter_json for assignment, _username in rows if assignment.group_filter_json)
        sector = sample.get("sector") or ""
        return "Group: {0}".format(sector)
    names = []
    for _assignment, username in rows:
        if username and username not in names:
            names.append(username)
    return ", ".join("@{0}".format(name) for name in names)


def list_submissions(
    db: Session,
    *,
    source: Optional[str] = None,
    sector: Optional[str] = None,
    task_type: Optional[str] = None,
    status: Optional[str] = None,
    username: Optional[str] = None,
) -> List[dict]:
    rows: List[dict] = []
    want_chat = source in (None, "", "all", "chat")
    want_task = source in (None, "", "all", "task")
    if want_chat:
        rows.extend(
            _chat_submissions(
                db,
                sector=sector,
                task_type=task_type,
                status=status,
                username=username,
            )
        )
    if want_task:
        rows.extend(
            _task_submissions(
                db,
                sector=sector,
                task_type=task_type,
                status=status,
                username=username,
            )
        )
    rows.sort(key=lambda row: row.get("created_at") or "", reverse=True)
    logger.info("admin submissions listed count=%s", len(rows))
    return rows[:500]


def _profile_fields(profile: Optional[Profile]) -> dict:
    if profile is None:
        return {
            "province": None,
            "first_language": None,
            "writing_level": None,
            "dialect": None,
            "mixes_english": None,
            "other_languages": [],
            "sectors": [],
            "work": None,
        }
    return {
        "province": profile.province,
        "first_language": profile.first_language,
        "writing_level": profile.writing_level,
        "dialect": profile.dialect,
        "mixes_english": profile.mixes_english,
        "other_languages": list(profile.other_languages or []),
        "sectors": list(profile.sectors or []),
        "work": profile.work,
    }


def _chat_submissions(db: Session, *, sector, task_type, status, username) -> List[dict]:
    stmt = (
        select(ChatItem, Chat, User, Profile)
        .join(Chat, Chat.id == ChatItem.chat_id)
        .join(User, User.id == Chat.user_id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(Chat.submitted_at.is_not(None), ChatItem.skipped.is_(False))
    )
    if sector:
        stmt = stmt.where(Chat.sector == sector)
    if status:
        stmt = stmt.where(ChatItem.status == status)
    if username:
        stmt = stmt.where(User.username == username.strip().lstrip("@").lower())
    payload = []
    for item, chat, user, profile in db.execute(stmt).all():
        kind_type = "image_text" if item.kind == "photo" else "translate"
        if task_type and task_type != kind_type:
            continue
        row = {
            "id": str(item.id),
            "source": "chat",
            "username": user.username,
            "sector": chat.sector,
            "task_type": kind_type,
            "language": item.confirmed_language or item.detected_language,
            "source_text": item.source_text,
            "output_text": item.output_text,
            "status": item.status,
            "vetting_score": item.vetting_score,
            "created_at": chat.submitted_at.isoformat() if chat.submitted_at else None,
            "chat_type": chat.chat_type,
            "kind": item.kind,
            "media_key": item.photo_key,
        }
        row.update(_profile_fields(profile))
        payload.append(row)
    return payload


def _task_submissions(db: Session, *, sector, task_type, status, username) -> List[dict]:
    stmt = (
        select(TaskSubmission, Task, TaskBatch, User, Profile)
        .join(Task, Task.id == TaskSubmission.task_id)
        .join(TaskBatch, TaskBatch.id == Task.batch_id)
        .join(User, User.id == TaskSubmission.user_id)
        .outerjoin(Profile, Profile.user_id == User.id)
    )
    if sector:
        stmt = stmt.where(TaskBatch.sector == sector)
    if task_type:
        stmt = stmt.where(TaskBatch.task_type == task_type)
    if status:
        stmt = stmt.where(TaskSubmission.status == status)
    if username:
        stmt = stmt.where(User.username == username.strip().lstrip("@").lower())
    payload = []
    for submission, task, batch, user, profile in db.execute(stmt).all():
        row = {
            "id": str(submission.id),
            "source": "task",
            "username": user.username,
            "sector": batch.sector,
            "task_type": batch.task_type,
            "language": submission.language,
            "source_text": task.source_text,
            "output_text": submission.output_text,
            "status": submission.status,
            "vetting_score": submission.vetting_score,
            "created_at": submission.created_at.isoformat() if submission.created_at else None,
            "chat_type": None,
            "kind": None,
            "media_key": task.media_key,
        }
        row.update(_profile_fields(profile))
        payload.append(row)
    return payload


def export_rows(rows: List[dict]) -> List[dict]:
    exported = []
    for row in rows:
        item = {}
        for key in EXPORT_KEYS:
            item[key] = row.get(key)
        exported.append(item)
    return exported


def render_export(rows: List[dict], fmt: str) -> tuple:
    exported = export_rows(rows)
    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(EXPORT_KEYS))
        writer.writeheader()
        for row in exported:
            flat = dict(row)
            flat["other_languages"] = json.dumps(row.get("other_languages") or [])
            flat["sectors"] = json.dumps(row.get("sectors") or [])
            writer.writerow(flat)
        return buffer.getvalue(), "text/csv", "submissions.csv"
    if fmt == "jsonl":
        lines = [json.dumps(row, ensure_ascii=False) for row in exported]
        body = "\n".join(lines)
        if body:
            body += "\n"
        return body, "application/x-ndjson", "submissions.jsonl"
    raise ValueError("format must be csv or jsonl")


def send_to_vetting(db: Session, ids: List[uuid.UUID], source: str) -> dict:
    if source not in ("chat", "task"):
        raise ValueError("source must be chat or task")
    lines = []
    targets = []
    if source == "chat":
        rows = db.execute(
            select(ChatItem, Chat, User, Profile)
            .join(Chat, Chat.id == ChatItem.chat_id)
            .join(User, User.id == Chat.user_id)
            .outerjoin(Profile, Profile.user_id == User.id)
            .where(ChatItem.id.in_(ids))
        ).all()
        found = {item.id: (item, chat, user, profile) for item, chat, user, profile in rows}
        if len(found) != len(set(ids)):
            raise LookupError("Submission not found")
        for item_id in ids:
            item, chat, user, profile = found[item_id]
            kind_type = "image_text" if item.kind == "photo" else "translate"
            line = {
                "id": str(item.id),
                "source": "chat",
                "username": user.username,
                "sector": chat.sector,
                "task_type": kind_type,
                "language": item.confirmed_language or item.detected_language,
                "source_text": item.source_text,
                "output_text": item.output_text,
                "chat_type": chat.chat_type,
                "kind": item.kind,
                "media_key": item.photo_key,
            }
            line.update(_profile_fields(profile))
            lines.append(line)
            targets.append(item)
    else:
        rows = db.execute(
            select(TaskSubmission, Task, TaskBatch, User, Profile)
            .join(Task, Task.id == TaskSubmission.task_id)
            .join(TaskBatch, TaskBatch.id == Task.batch_id)
            .join(User, User.id == TaskSubmission.user_id)
            .outerjoin(Profile, Profile.user_id == User.id)
            .where(TaskSubmission.id.in_(ids))
        ).all()
        found = {
            submission.id: (submission, task, batch, user, profile)
            for submission, task, batch, user, profile in rows
        }
        if len(found) != len(set(ids)):
            raise LookupError("Submission not found")
        for item_id in ids:
            submission, task, batch, user, profile = found[item_id]
            line = {
                "id": str(submission.id),
                "source": "task",
                "username": user.username,
                "sector": batch.sector,
                "task_type": batch.task_type,
                "language": submission.language,
                "source_text": task.source_text,
                "output_text": submission.output_text,
                "media_key": task.media_key,
            }
            line.update(_profile_fields(profile))
            lines.append(line)
            targets.append(submission)

    try:
        batch_id = deliver_jsonl(lines)
    except VettingDeliveryError as exc:
        raise RuntimeError(str(exc))
    for target in targets:
        target.status = "sent_to_vetting"
        target.vetting_batch_id = batch_id
    db.flush()
    logger.info("vetting marked batch_id=%s count=%s source=%s", batch_id, len(targets), source)
    return {"batch_id": batch_id, "count": len(targets)}


def apply_vetting_callback(db: Session, batch_id: str, items: List[dict]) -> int:
    updated = 0
    for item in items:
        source = item["source"]
        row = None
        if source == "chat":
            row = db.get(ChatItem, item["id"])
        elif source == "task":
            row = db.get(TaskSubmission, item["id"])
        if row is None or row.vetting_batch_id != batch_id:
            raise LookupError("Submission not found for this batch")
        row.status = item["status"]
        row.vetting_score = item.get("vetting_score")
        row.vetted_at = datetime.now(timezone.utc)
        updated += 1
    db.flush()
    logger.info("vetting callback batch_id=%s count=%s", batch_id, updated)
    return updated


def list_payment_requests(db: Session) -> List[dict]:
    rows = db.execute(
        select(PaymentRequest, User)
        .join(User, User.id == PaymentRequest.user_id)
        .order_by(PaymentRequest.created_at.desc())
        .limit(200)
    ).all()
    payload = []
    for payment, user in rows:
        payload.append(
            {
                "id": str(payment.id),
                "user_id": str(user.id),
                "username": user.username,
                "method": payment.method,
                "message": payment.message,
                "status": payment.status,
                "created_at": payment.created_at.isoformat() if payment.created_at else None,
            }
        )
    logger.info("admin payments listed count=%s", len(payload))
    return payload


def new_payment_count(db: Session) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(PaymentRequest)
            .where(PaymentRequest.status == "new")
        )
        or 0
    )
