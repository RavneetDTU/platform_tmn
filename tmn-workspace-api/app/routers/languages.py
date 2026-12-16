from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends

from app.constants import LANGUAGES
from app.deps import get_current_user
from app.models import User
from app.schemas import LanguageOut

router = APIRouter(tags=["languages"])


@router.get("/languages", response_model=List[LanguageOut])
def list_languages(_user: User = Depends(get_current_user)) -> List[LanguageOut]:
    return [LanguageOut(code=name, name=name) for name in LANGUAGES]
