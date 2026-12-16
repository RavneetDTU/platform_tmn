from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.schemas import ConfigOut

router = APIRouter(tags=["config"])


@router.get("/config", response_model=ConfigOut)
def get_config() -> ConfigOut:
    return ConfigOut(chat_workspace_enabled=settings.chat_workspace_enabled)
