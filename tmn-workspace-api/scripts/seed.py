#!/usr/bin/env python3
"""Seed an admin, sipho_n, and 20 sample isiZulu tasks.

Idempotent: existing usernames are reused. The sample batch is skipped if
a batch named "Sample isiZulu tasks" already exists.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.models import Profile, Task, TaskAssignment, TaskBatch, User  # noqa: E402

SAMPLE_NAME = "Sample isiZulu tasks"
SECTORS = ("banking_fintech", "healthcare", "education", "hospitality")
TYPES = ("translate", "answer", "summarise", "image_text", "rank")
PROMPTS = (
    "Sawubona, ungisize ngokuvula i-akhawunti.",
    "Where is the nearest clinic that is open today?",
    "Explain this school notice in isiZulu.",
    "A guest asks for a late checkout.",
    "How do I send money to another bank?",
    "The nurse says the medicine is ready.",
    "Summarise this parent-teacher note.",
    "Which room is quieter for a family?",
    "What documents do I need for a savings account?",
    "The poster says the clinic is closed on Friday.",
    "Translate this homework instruction.",
    "A customer wants to report a lost card.",
    "Write the hotel breakfast times in isiZulu.",
    "Explain this discharge note simply.",
    "Rank these replies from clearest to hardest.",
    "The teacher asks who finished the exercise.",
    "How do I pay a school fee from my phone?",
    "A patient asks what the tablet is for.",
    "Welcome a guest and offer help with luggage.",
    "Describe this bank queue screen in isiZulu.",
)


def _get_or_create_user(db, *, email, username, role, status) -> User:
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if user is None and email:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        user = User(email=email, username=username, role=role, status=status)
        db.add(user)
        db.flush()
        print("created user {0}".format(username))
        return user
    user.username = username
    user.role = role
    user.status = status
    if email and not user.email:
        user.email = email
    db.flush()
    print("updated user {0}".format(username))
    return user


def main() -> None:
    db = SessionLocal()
    try:
        admin = _get_or_create_user(
            db,
            email="admin@translateme.network",
            username="admin",
            role="admin",
            status="approved",
        )
        sipho = _get_or_create_user(
            db,
            email="sipho@example.com",
            username="sipho_n",
            role="contributor",
            status="approved",
        )
        if db.get(Profile, sipho.id) is None:
            db.add(
                Profile(
                    user_id=sipho.id,
                    display_name="Sipho N",
                    province="Gauteng",
                    first_language="isiZulu",
                    writing_level="native",
                    dialect=None,
                    mixes_english=True,
                    other_languages=["English"],
                    sectors=list(SECTORS),
                    work="Bank or fintech worker",
                    age_confirmed=True,
                    terms_accepted_at=datetime.now(timezone.utc),
                )
            )
            db.flush()
            print("created profile sipho_n")

        existing = db.execute(
            select(TaskBatch).where(TaskBatch.name == SAMPLE_NAME)
        ).scalar_one_or_none()
        if existing is not None:
            db.commit()
            print("sample batch already present id={0}".format(existing.id))
            return

        batch = TaskBatch(
            name=SAMPLE_NAME,
            task_type="translate",
            sector="education",
            language="isiZulu",
            instructions="Write the isiZulu version. Keep the meaning, use everyday words.",
            answers_needed=1,
            created_by=admin.id,
        )
        db.add(batch)
        db.flush()
        now = datetime.now(timezone.utc)
        for index, prompt in enumerate(PROMPTS):
            sector = SECTORS[index % len(SECTORS)]
            task_batch = batch
            if index % 4 != 0:
                task_batch = TaskBatch(
                    name="{0} {1}".format(SAMPLE_NAME, index + 1),
                    task_type=TYPES[index % len(TYPES)],
                    sector=sector,
                    language="isiZulu",
                    instructions=batch.instructions,
                    answers_needed=1,
                    created_by=admin.id,
                )
                db.add(task_batch)
                db.flush()
            task = Task(
                batch_id=task_batch.id,
                source_text=prompt,
                status="open",
            )
            db.add(task)
            db.flush()
            if index < 8:
                db.add(
                    TaskAssignment(
                        task_id=task.id,
                        user_id=sipho.id,
                        open_pool=False,
                        status="assigned",
                        assigned_at=now,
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
        db.commit()
        print("seeded 20 tasks; 8 assigned to sipho_n; 12 in the open pool")
        print("admin HTML login uses ADMIN_EMAIL and ADMIN_PASSWORD")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
