from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.constants import FORBIDDEN_SNAPSHOT_FIELDS, LANGUAGES, SECTORS
from app.db import get_db
from app.deps import enforce_rate_limit, get_current_user
from app.models import Chat, ChatItem, User
from app.schemas import (
    ChatCreateIn,
    ChatDraftIn,
    ChatItemOut,
    ChatOut,
)

logger = logging.getLogger("tmn")

router = APIRouter(prefix="/chats", tags=["chats"])


def _forbidden_key(value: Any) -> Optional[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FORBIDDEN_SNAPSHOT_FIELDS:
                return str(key)
            found = _forbidden_key(item)
            if found:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _forbidden_key(item)
            if found:
                return found
    return None


def _reject_identifiers(payload: Any) -> None:
    found = _forbidden_key(payload)
    if found:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Forbidden field: {0}".format(found),
        )


def _progress(items: List[ChatItem]) -> tuple:
    done = 0
    for item in items:
        if item.skipped or (item.confirmed_language and (item.output_text or "").strip()):
            done += 1
    return done, len(items)


def _chat_out(chat: Chat, include_items: bool) -> ChatOut:
    items = list(chat.items)
    done, total = _progress(items)
    return ChatOut(
        id=chat.id,
        chat_type=chat.chat_type,
        sector=chat.sector,
        consent_confirmed=chat.consent_confirmed,
        summary_text=chat.summary_text,
        created_at=chat.created_at,
        submitted_at=chat.submitted_at,
        done=done,
        total=total,
        items=[ChatItemOut.model_validate(item) for item in items] if include_items else None,
    )


def _own_chat(db: Session, chat_id: uuid.UUID, user: User) -> Chat:
    chat = db.get(Chat, chat_id)
    if chat is None or chat.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    return chat


@router.post("", response_model=ChatOut)
async def create_chat(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatOut:
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON")
    _reject_identifiers(payload)
    if not settings.chat_workspace_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chat workspace is disabled",
        )
    try:
        body = ChatCreateIn.model_validate(payload)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    if body.consent_confirmed is not True:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="consent_confirmed must be true",
        )
    if body.sector not in SECTORS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sector")
    if not body.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="At least one item is required"
        )
    if len(body.items) > settings.max_items_per_submission:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Too many items")
    positions = [item.position for item in body.items]
    if len(positions) != len(set(positions)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Duplicate item position"
        )
    prefix = "uploads/{0}/".format(user.id)
    for item in body.items:
        if item.kind == "text" and not (item.source_text or "").strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="source_text is required for text items",
            )
        if item.kind == "photo" and item.photo_key:
            if not item.photo_key.startswith(prefix):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid photo_key"
                )
    enforce_rate_limit(db, user.id)
    chat = Chat(
        user_id=user.id,
        chat_type=body.chat_type,
        sector=body.sector,
        consent_confirmed=True,
    )
    db.add(chat)
    db.flush()
    for item in body.items:
        db.add(
            ChatItem(
                chat_id=chat.id,
                position=item.position,
                kind=item.kind,
                speaker_label=item.speaker_label.strip() or "Speaker",
                source_text=item.source_text if item.kind == "text" else None,
                photo_key=item.photo_key if item.kind == "photo" else None,
                detected_language=item.detected_language,
                skipped=False,
                status="new",
            )
        )
    db.flush()
    db.refresh(chat)
    logger.info("chat created id=%s user_id=%s item_count=%s", chat.id, user.id, len(body.items))
    return _chat_out(chat, include_items=True)


@router.put("/{chat_id}/items", response_model=ChatOut)
async def update_items(
    chat_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatOut:
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON")
    _reject_identifiers(payload)
    try:
        body = ChatDraftIn.model_validate(payload)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    chat = _own_chat(db, chat_id, user)
    if chat.submitted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Chat is already submitted"
        )
    by_id = {item.id: item for item in chat.items}
    by_position = {item.position: item for item in chat.items}
    for draft in body.items:
        row = by_id.get(draft.id) if draft.id else None
        if row is None:
            row = by_position.get(draft.position)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown chat item"
            )
        if draft.confirmed_language and draft.confirmed_language not in LANGUAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid language"
            )
        row.confirmed_language = draft.confirmed_language
        row.output_text = draft.output_text
        row.skipped = bool(draft.skipped)
        if draft.photo_key:
            prefix = "uploads/{0}/".format(user.id)
            if not draft.photo_key.startswith(prefix):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid photo_key"
                )
            row.photo_key = draft.photo_key
    if "summary_text" in payload:
        chat.summary_text = body.summary_text
    db.flush()
    db.refresh(chat)
    logger.info("chat draft updated id=%s item_count=%s", chat.id, len(body.items))
    return _chat_out(chat, include_items=True)


@router.post("/{chat_id}/submit", response_model=ChatOut)
def submit_chat(
    chat_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatOut:
    chat = _own_chat(db, chat_id, user)
    if not chat.consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="consent_confirmed must be true",
        )
    if chat.submitted_at is not None:
        return _chat_out(chat, include_items=True)
    if not chat.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="At least one item is required"
        )
    for item in chat.items:
        if item.skipped:
            continue
        if not (item.output_text or "").strip() or not item.confirmed_language:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Each item needs a language and output, or must be skipped",
            )
        if item.confirmed_language not in LANGUAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid language"
            )
    enforce_rate_limit(db, user.id)
    chat.submitted_at = datetime.now(timezone.utc)
    db.flush()
    logger.info("chat submitted id=%s user_id=%s item_count=%s", chat.id, user.id, len(chat.items))
    return _chat_out(chat, include_items=True)


@router.get("", response_model=List[ChatOut])
def list_chats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ChatOut]:
    chats = db.execute(
        select(Chat).where(Chat.user_id == user.id).order_by(Chat.created_at.desc())
    ).scalars().all()
    for chat in chats:
        _ = list(chat.items)
    logger.info("chats listed user_id=%s count=%s", user.id, len(chats))
    return [_chat_out(chat, include_items=False) for chat in chats]


@router.get("/{chat_id}", response_model=ChatOut)
def get_chat(
    chat_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatOut:
    chat = _own_chat(db, chat_id, user)
    return _chat_out(chat, include_items=True)
