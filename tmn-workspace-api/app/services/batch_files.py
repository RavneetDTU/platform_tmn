from __future__ import annotations

import csv
import io
import json
import logging
import uuid
import zipfile
from datetime import date
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.constants import ASSIGN_MODES, LANGUAGES, SECTORS, TASK_TYPES
from app.models import Task, TaskAssignment, TaskBatch, User
from app.services import r2

logger = logging.getLogger("tmn")

MAX_ZIP_BYTES = 50 * 1024 * 1024
MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
}


class BatchError(Exception):
    pass


def _clean(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _rows_from_csv(raw: bytes) -> List[Dict[str, Optional[str]]]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "source_text" not in reader.fieldnames and "media_key" not in reader.fieldnames:
        raise BatchError("CSV needs source_text and/or media_key columns")
    rows = []
    for row in reader:
        source_text = _clean(row.get("source_text"))
        media_key = _clean(row.get("media_key"))
        if not source_text and not media_key:
            continue
        rows.append({"source_text": source_text, "media_key": media_key})
    return rows


def _rows_from_json(raw: bytes) -> List[Dict[str, Optional[str]]]:
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise BatchError("JSON file could not be read")
    if isinstance(data, dict):
        data = data.get("tasks")
    if not isinstance(data, list):
        raise BatchError("JSON must be an array of tasks")
    rows = []
    for item in data:
        if not isinstance(item, dict):
            raise BatchError("Each JSON task must be an object")
        source_text = _clean(item.get("source_text"))
        media_key = _clean(item.get("media_key"))
        if not source_text and not media_key:
            continue
        rows.append({"source_text": source_text, "media_key": media_key})
    return rows


def parse_task_file(filename: str, raw: bytes) -> List[Dict[str, Optional[str]]]:
    name = (filename or "").lower()
    if name.endswith(".zip"):
        return _rows_from_zip(raw)
    if name.endswith(".json"):
        return _rows_from_json(raw)
    if name.endswith(".csv"):
        return _rows_from_csv(raw)
    raise BatchError("Upload a CSV, JSON, or ZIP file")


def _rows_from_zip(raw: bytes) -> List[Dict[str, Any]]:
    if len(raw) > MAX_ZIP_BYTES:
        raise BatchError("ZIP is too large")
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:
        raise BatchError("ZIP file could not be read")
    media = {}
    manifest_name = None
    manifest_bytes = None
    total = 0
    for info in archive.infolist():
        if info.is_dir():
            continue
        total += info.file_size
        if total > MAX_ZIP_BYTES:
            raise BatchError("ZIP is too large")
        base = info.filename.replace("\\", "/").split("/")[-1]
        if not base or base.startswith("."):
            continue
        payload = archive.read(info)
        lower = base.lower()
        if manifest_name is None and (lower.endswith(".csv") or lower.endswith(".json")):
            manifest_name = base
            manifest_bytes = payload
            continue
        media[base] = payload
        media[lower] = payload
    if manifest_bytes is None or manifest_name is None:
        raise BatchError("ZIP needs a CSV or JSON manifest")
    if manifest_name.lower().endswith(".json"):
        rows = _rows_from_json(manifest_bytes)
    else:
        rows = _rows_from_csv(manifest_bytes)
    for row in rows:
        key = row.get("media_key")
        if not key:
            continue
        base = str(key).replace("\\", "/").split("/")[-1]
        blob = media.get(base) or media.get(base.lower())
        if blob is not None:
            row["media_bytes"] = blob
            row["media_name"] = base
    return rows


def _usernames(values: List[str]) -> List[str]:
    found = []
    for value in values:
        for part in value.split(","):
            name = part.strip().lstrip("@").lower()
            if name and name not in found:
                found.append(name)
    return found


def create_batch(
    db: Session,
    *,
    admin_id: uuid.UUID,
    name: str,
    task_type: str,
    sector: str,
    language: str,
    instructions: str,
    assign_mode: str,
    usernames: List[str],
    due_date: Optional[date],
    answers_needed: int,
    filename: str,
    file_bytes: bytes,
) -> TaskBatch:
    if task_type not in TASK_TYPES:
        raise BatchError("Invalid task_type")
    if sector not in SECTORS:
        raise BatchError("Invalid sector")
    if language not in LANGUAGES:
        raise BatchError("Invalid language")
    if assign_mode not in ASSIGN_MODES:
        raise BatchError("Invalid assign_mode")
    if answers_needed < 1:
        raise BatchError("answers_needed must be at least 1")
    if not instructions.strip():
        raise BatchError("Instructions are required")
    cleaned_name = name.strip() or filename.rsplit(".", 1)[0] or "Task batch"
    handles = _usernames(usernames)
    users_by_name = {}
    if assign_mode == "usernames":
        if not handles:
            raise BatchError("Add at least one username")
        rows = db.execute(select(User).where(User.username.in_(handles))).scalars().all()
        users_by_name = {row.username: row for row in rows}
        missing = [handle for handle in handles if handle not in users_by_name]
        if missing:
            raise BatchError("Unknown username")
    rows = parse_task_file(filename, file_bytes)
    if not rows:
        raise BatchError("No tasks in file")

    batch = TaskBatch(
        name=cleaned_name,
        task_type=task_type,
        sector=sector,
        language=language,
        instructions=instructions.strip(),
        answers_needed=answers_needed,
        due_date=due_date,
        created_by=admin_id,
    )
    db.add(batch)
    db.flush()

    tasks = []
    stored_media = 0
    for row in rows:
        media_key = row.get("media_key")
        blob = row.get("media_bytes")
        if blob and row.get("media_name"):
            ext = "." + str(row["media_name"]).rsplit(".", 1)[-1].lower()
            content_type = MEDIA_TYPES.get(ext, "application/octet-stream")
            media_key = "batch/{0}/{1}".format(batch.id, uuid.uuid4())
            if settings.r2_configured():
                r2.put_bytes(media_key, blob, content_type)
            stored_media += 1
        task = Task(
            batch_id=batch.id,
            source_text=row.get("source_text"),
            media_key=media_key,
            status="open",
        )
        db.add(task)
        tasks.append(task)
    db.flush()

    group_filter = {"language": language, "sector": sector}
    for index, task in enumerate(tasks):
        for slot in range(answers_needed):
            if assign_mode == "usernames":
                handle = handles[(index * answers_needed + slot) % len(handles)]
                db.add(
                    TaskAssignment(
                        task_id=task.id,
                        user_id=users_by_name[handle].id,
                        open_pool=False,
                        status="assigned",
                        assigned_at=date_now(),
                    )
                )
            elif assign_mode == "group":
                db.add(
                    TaskAssignment(
                        task_id=task.id,
                        user_id=None,
                        group_filter_json=group_filter,
                        open_pool=False,
                        status="assigned",
                    )
                )
            else:
                db.add(
                    TaskAssignment(
                        task_id=task.id,
                        user_id=None,
                        open_pool=True,
                        status="assigned",
                    )
                )
    db.flush()
    logger.info(
        "batch created id=%s task_count=%s media_count=%s",
        batch.id,
        len(tasks),
        stored_media,
    )
    return batch


def date_now():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc)
