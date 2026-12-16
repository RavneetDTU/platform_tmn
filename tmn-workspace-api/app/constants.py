from __future__ import annotations

import re

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")

LANGUAGES = ("isiZulu", "English", "Mixed", "Other")

FIRST_LANGUAGES = ("isiZulu", "isiXhosa", "Sesotho", "Afrikaans", "English")

PROFILE_OTHER_LANGUAGES = ("English", "isiXhosa", "Sesotho", "Afrikaans")

SECTORS = ("banking_fintech", "healthcare", "education", "hospitality")

SECTOR_LABELS = {
    "banking_fintech": "Banking & Fintech",
    "healthcare": "Healthcare",
    "education": "Education",
    "hospitality": "Hospitality",
}

PROVINCES = (
    "Eastern Cape",
    "Free State",
    "Gauteng",
    "KwaZulu-Natal",
    "Limpopo",
    "Mpumalanga",
    "Northern Cape",
    "North West",
    "Western Cape",
)

WRITING_LEVELS = ("beginner", "intermediate", "fluent", "native")

WORK_OPTIONS = (
    "Nurse",
    "Doctor",
    "Teacher",
    "Bank or fintech worker",
    "Hotel or restaurant worker",
    "Student",
    "Translator",
    "Other",
)

TASK_TYPES = ("image_text", "translate", "summarise", "answer", "rank")

TASK_TYPE_LABELS = {
    "image_text": "Image → isiZulu text",
    "translate": "Translate",
    "summarise": "Summarise",
    "answer": "Answer",
    "rank": "Rank",
}

CHAT_TYPES = ("private", "group", "channel")
ITEM_KINDS = ("text", "photo")
ITEM_STATUSES = ("new", "sent_to_vetting", "vetted", "rejected")
USER_ROLES = ("contributor", "admin")
USER_STATUSES = ("under_review", "approved", "on_hold")
ASSIGNMENT_STATUSES = ("assigned", "submitted", "skipped")
TASK_STATUSES = ("open", "done")
PAYMENT_STATUSES = ("new", "contacted", "closed")
ASSIGN_MODES = ("usernames", "group", "open_pool")

FORBIDDEN_SNAPSHOT_FIELDS = frozenset(
    {
        "user_id",
        "username",
        "phone",
        "chat_id",
        "sender_id",
        "userId",
        "chatId",
        "title",
        "group_name",
    }
)

DIGIT_RUN_RE = re.compile(r"\d{8,}")
