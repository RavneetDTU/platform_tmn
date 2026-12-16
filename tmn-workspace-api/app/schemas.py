from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class HealthOut(BaseModel):
    ok: bool


class ConfigOut(BaseModel):
    chat_workspace_enabled: bool


class AuthStartIn(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None

    @model_validator(mode="after")
    def exactly_one_target(self) -> "AuthStartIn":
        email_set = bool(self.email)
        phone_set = bool(self.phone)
        if email_set == phone_set:
            raise ValueError("Provide exactly one of email or phone")
        return self


class AuthVerifyIn(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    code: str

    @model_validator(mode="after")
    def exactly_one_target(self) -> "AuthVerifyIn":
        email_set = bool(self.email)
        phone_set = bool(self.phone)
        if email_set == phone_set:
            raise ValueError("Provide exactly one of email or phone")
        return self


class AuthRefreshIn(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: Optional[str] = None
    phone: Optional[str] = None
    username: Optional[str] = None
    role: str
    status: str
    created_at: datetime


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    display_name: str
    province: str
    first_language: str
    writing_level: str
    dialect: Optional[str] = None
    mixes_english: bool
    other_languages: List[str]
    sectors: List[str]
    work: Optional[str] = None
    age_confirmed: bool
    terms_accepted_at: Optional[datetime] = None


class MeOut(BaseModel):
    user: UserOut
    profile: Optional[ProfileOut] = None


class ProfileIn(BaseModel):
    username: str
    display_name: str
    province: str
    first_language: str
    writing_level: str
    dialect: Optional[str] = None
    mixes_english: bool
    other_languages: List[str] = Field(default_factory=list)
    sectors: List[str]
    work: Optional[str] = None
    age_confirmed: bool
    terms_accepted: bool


class AuthVerifyOut(BaseModel):
    access_token: str
    refresh_token: str
    user: UserOut


class AuthRefreshOut(BaseModel):
    access_token: str


class AuthStartOut(BaseModel):
    sent: bool


class LanguageOut(BaseModel):
    code: str
    name: str


class MeStatsOut(BaseModel):
    done_today: int
    approved_total: int
    assigned_count: int
    open_pool_count: int
    waiting_review: int


class PresignIn(BaseModel):
    content_type: str
    size: int = Field(..., ge=1)


class PresignOut(BaseModel):
    upload_url: str
    key: str


class ChatItemIn(BaseModel):
    position: int = Field(..., ge=1)
    kind: Literal["text", "photo"]
    speaker_label: str
    source_text: Optional[str] = None
    photo_key: Optional[str] = None
    detected_language: Optional[str] = None


class ChatCreateIn(BaseModel):
    chat_type: Literal["private", "group", "channel"]
    sector: str
    consent_confirmed: bool
    items: List[ChatItemIn]


class ChatDraftItemIn(BaseModel):
    id: Optional[uuid.UUID] = None
    position: int = Field(..., ge=1)
    confirmed_language: Optional[str] = None
    output_text: Optional[str] = None
    skipped: bool = False
    photo_key: Optional[str] = None


class ChatDraftIn(BaseModel):
    items: List[ChatDraftItemIn]
    summary_text: Optional[str] = None


class ChatItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    position: int
    kind: str
    speaker_label: str
    source_text: Optional[str] = None
    photo_key: Optional[str] = None
    detected_language: Optional[str] = None
    confirmed_language: Optional[str] = None
    output_text: Optional[str] = None
    skipped: bool
    status: str
    vetting_score: Optional[float] = None
    vetted_at: Optional[datetime] = None


class ChatOut(BaseModel):
    id: uuid.UUID
    chat_type: str
    sector: str
    consent_confirmed: bool
    summary_text: Optional[str] = None
    created_at: datetime
    submitted_at: Optional[datetime] = None
    done: int
    total: int
    items: Optional[List[ChatItemOut]] = None


class TaskBatchOut(BaseModel):
    id: uuid.UUID
    name: str
    task_type: str
    sector: str
    language: str
    instructions: str
    answers_needed: int
    due_date: Optional[date] = None


class TaskBodyOut(BaseModel):
    id: uuid.UUID
    source_text: Optional[str] = None
    media_key: Optional[str] = None
    media_url: Optional[str] = None
    status: str


class TaskNextOut(BaseModel):
    task: TaskBodyOut
    batch: TaskBatchOut
    assigned: bool


class TaskSubmitIn(BaseModel):
    output_text: str = Field(..., min_length=1)
    language: str = Field(..., min_length=1)


class OkOut(BaseModel):
    ok: bool


class PaymentRequestIn(BaseModel):
    method: str = Field(..., min_length=1, max_length=80)
    message: Optional[str] = Field(default=None, max_length=2000)


class PaymentRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    method: str
    message: Optional[str] = None
    status: str
    created_at: datetime


class SendToVettingIn(BaseModel):
    ids: List[uuid.UUID] = Field(..., min_length=1)
    source: Literal["chat", "task"]


class SendToVettingOut(BaseModel):
    batch_id: str
    count: int


class VettingResultIn(BaseModel):
    id: uuid.UUID
    source: Literal["chat", "task"]
    vetting_score: Optional[float] = None
    status: Literal["vetted", "rejected"]


class VettingCallbackIn(BaseModel):
    batch_id: str = Field(..., min_length=1)
    items: List[VettingResultIn] = Field(..., min_length=1)


class PaymentStatusIn(BaseModel):
    status: Literal["new", "contacted", "closed"]
