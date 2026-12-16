"""add telegram_username to users

Revision ID: 002_telegram_username
Revises: 001_initial
Create Date: 2026-12-12

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_telegram_username"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("telegram_username", sa.Text(), nullable=True))
    op.create_index(
        "ix_users_telegram_username",
        "users",
        ["telegram_username"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_users_telegram_username", table_name="users")
    op.drop_column("users", "telegram_username")
