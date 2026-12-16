"""reshape users, chats, tasks, and payments to the platform spec

Revision ID: 003_platform
Revises: 002_telegram_username
Create Date: 2026-12-16

"""
from __future__ import annotations

import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "003_platform"
down_revision: Union[str, None] = "002_telegram_username"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.Text(), nullable=True))
    op.add_column(
        "users",
        sa.Column("role", sa.Text(), nullable=False, server_default="contributor"),
    )
    op.add_column(
        "users",
        sa.Column("status", sa.Text(), nullable=False, server_default="under_review"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.drop_index("ix_users_telegram_username", table_name="users")
    op.drop_column("users", "telegram_username")
    op.drop_column("users", "display_name")

    op.create_table(
        "profiles",
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("province", sa.Text(), nullable=False),
        sa.Column("first_language", sa.Text(), nullable=False),
        sa.Column("writing_level", sa.Text(), nullable=False),
        sa.Column("dialect", sa.Text(), nullable=True),
        sa.Column("mixes_english", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("other_languages", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("sectors", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("work", sa.Text(), nullable=True),
        sa.Column("age_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "chats",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("chat_type", sa.Text(), nullable=False),
        sa.Column("sector", sa.Text(), nullable=False),
        sa.Column("consent_confirmed", sa.Boolean(), nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_chats_user_id", "chats", ["user_id"])
    op.create_table(
        "chat_items",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("chat_id", sa.Uuid(as_uuid=True), sa.ForeignKey("chats.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("speaker_label", sa.Text(), nullable=False),
        sa.Column("source_text", sa.Text(), nullable=True),
        sa.Column("photo_key", sa.Text(), nullable=True),
        sa.Column("detected_language", sa.Text(), nullable=True),
        sa.Column("confirmed_language", sa.Text(), nullable=True),
        sa.Column("output_text", sa.Text(), nullable=True),
        sa.Column("skipped", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.Text(), nullable=False, server_default="new"),
        sa.Column("vetting_score", sa.Float(), nullable=True),
        sa.Column("vetted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("vetting_batch_id", sa.Text(), nullable=True),
        sa.UniqueConstraint("chat_id", "position", name="uq_chat_items_position"),
    )
    op.create_index("ix_chat_items_chat_id", "chat_items", ["chat_id"])

    op.create_table(
        "task_batches",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("task_type", sa.Text(), nullable=False),
        sa.Column("sector", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False, server_default=""),
        sa.Column("answers_needed", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("created_by", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.add_column("tasks", sa.Column("batch_id", sa.Uuid(as_uuid=True), nullable=True))
    _backfill_task_batches()
    op.alter_column("tasks", "batch_id", nullable=False)
    op.create_foreign_key("fk_tasks_batch_id", "tasks", "task_batches", ["batch_id"], ["id"])
    op.create_index("ix_tasks_batch_id", "tasks", ["batch_id"])

    op.create_table(
        "task_assignments",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("task_id", sa.Uuid(as_uuid=True), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("group_filter_json", JSONB, nullable=True),
        sa.Column("open_pool", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.Text(), nullable=False, server_default="assigned"),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_task_assignments_task_id", "task_assignments", ["task_id"])
    op.create_index("ix_task_assignments_user_id", "task_assignments", ["user_id"])
    op.create_index(
        "ix_task_assignments_status_pool",
        "task_assignments",
        ["status", "open_pool", "assigned_at"],
    )
    _backfill_assignments()

    op.drop_index("ix_tasks_language", table_name="tasks")
    op.drop_index("ix_tasks_assigned_to", table_name="tasks")
    op.drop_index("ix_tasks_status_language_assigned", table_name="tasks")
    op.drop_column("tasks", "kind")
    op.drop_column("tasks", "language")
    op.drop_column("tasks", "instructions")
    op.drop_column("tasks", "assigned_to")
    op.drop_column("tasks", "assigned_at")
    op.execute("UPDATE tasks SET status = 'open' WHERE status <> 'done'")

    op.alter_column("task_submissions", "transcription", new_column_name="output_text")
    op.add_column("task_submissions", sa.Column("status", sa.Text(), nullable=True))
    op.execute(
        """
        UPDATE task_submissions
        SET status = CASE review_status
            WHEN 'approved' THEN 'vetted'
            WHEN 'vetted' THEN 'vetted'
            WHEN 'rejected' THEN 'rejected'
            WHEN 'sent_to_vetting' THEN 'sent_to_vetting'
            ELSE 'new'
        END
        """
    )
    op.alter_column("task_submissions", "status", nullable=False, server_default="new")
    op.drop_column("task_submissions", "review_status")
    op.add_column("task_submissions", sa.Column("vetting_score", sa.Float(), nullable=True))
    op.add_column("task_submissions", sa.Column("vetted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("task_submissions", sa.Column("vetting_batch_id", sa.Text(), nullable=True))

    op.drop_column("payment_requests", "full_name")
    op.drop_column("payment_requests", "email")
    op.drop_column("payment_requests", "phone")
    op.drop_column("payment_requests", "country")


def _backfill_task_batches() -> None:
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT DISTINCT language FROM tasks")).fetchall()
    for (language,) in rows:
        batch_id = uuid.uuid4()
        label = language or "Other"
        conn.execute(
            sa.text(
                """
                INSERT INTO task_batches
                    (id, name, task_type, sector, language, instructions, answers_needed, created_by)
                VALUES
                    (:id, :name, 'translate', 'education', :language, '', 1, NULL)
                """
            ),
            {"id": batch_id, "name": "Legacy {0}".format(label), "language": label},
        )
        if language is None:
            conn.execute(
                sa.text("UPDATE tasks SET batch_id = :batch_id WHERE language IS NULL"),
                {"batch_id": batch_id},
            )
        else:
            conn.execute(
                sa.text("UPDATE tasks SET batch_id = :batch_id WHERE language = :language"),
                {"batch_id": batch_id, "language": language},
            )


def _backfill_assignments() -> None:
    conn = op.get_bind()
    rows = conn.execute(
        sa.text("SELECT id, assigned_to, assigned_at, status FROM tasks")
    ).fetchall()
    for row in rows:
        if row.status == "done":
            continue
        if row.assigned_to is not None:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO task_assignments
                        (id, task_id, user_id, open_pool, status, assigned_at)
                    VALUES
                        (:id, :task_id, :user_id, false, 'assigned', :assigned_at)
                    """
                ),
                {
                    "id": uuid.uuid4(),
                    "task_id": row.id,
                    "user_id": row.assigned_to,
                    "assigned_at": row.assigned_at,
                },
            )
        else:
            conn.execute(
                sa.text(
                    """
                    INSERT INTO task_assignments
                        (id, task_id, user_id, open_pool, status, assigned_at)
                    VALUES
                        (:id, :task_id, NULL, true, 'assigned', NULL)
                    """
                ),
                {"id": uuid.uuid4(), "task_id": row.id},
            )


def downgrade() -> None:
    op.add_column("payment_requests", sa.Column("country", sa.Text(), nullable=True))
    op.add_column("payment_requests", sa.Column("phone", sa.Text(), nullable=True))
    op.add_column("payment_requests", sa.Column("email", sa.Text(), nullable=True))
    op.add_column("payment_requests", sa.Column("full_name", sa.Text(), nullable=True))
    op.execute("UPDATE payment_requests SET full_name = '', email = '', country = ''")
    op.alter_column("payment_requests", "full_name", nullable=False)
    op.alter_column("payment_requests", "email", nullable=False)
    op.alter_column("payment_requests", "country", nullable=False)

    op.drop_column("task_submissions", "vetting_batch_id")
    op.drop_column("task_submissions", "vetted_at")
    op.drop_column("task_submissions", "vetting_score")
    op.add_column(
        "task_submissions",
        sa.Column("review_status", sa.Text(), nullable=False, server_default="pending"),
    )
    op.drop_column("task_submissions", "status")
    op.alter_column("task_submissions", "output_text", new_column_name="transcription")

    op.add_column("tasks", sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tasks", sa.Column("assigned_to", sa.Uuid(as_uuid=True), nullable=True))
    op.add_column("tasks", sa.Column("instructions", sa.Text(), nullable=False, server_default=""))
    op.add_column("tasks", sa.Column("language", sa.Text(), nullable=True))
    op.add_column("tasks", sa.Column("kind", sa.Text(), nullable=False, server_default="translate"))
    op.execute(
        """
        UPDATE tasks AS t
        SET language = b.language
        FROM task_batches AS b
        WHERE t.batch_id = b.id
        """
    )
    op.alter_column("tasks", "language", nullable=False)
    op.create_index("ix_tasks_language", "tasks", ["language"])
    op.create_index("ix_tasks_assigned_to", "tasks", ["assigned_to"])
    op.create_index(
        "ix_tasks_status_language_assigned",
        "tasks",
        ["status", "language", "assigned_at"],
    )
    op.drop_index("ix_task_assignments_status_pool", table_name="task_assignments")
    op.drop_index("ix_task_assignments_user_id", table_name="task_assignments")
    op.drop_index("ix_task_assignments_task_id", table_name="task_assignments")
    op.drop_table("task_assignments")
    op.drop_constraint("fk_tasks_batch_id", "tasks", type_="foreignkey")
    op.drop_index("ix_tasks_batch_id", table_name="tasks")
    op.drop_column("tasks", "batch_id")
    op.drop_table("task_batches")
    op.drop_index("ix_chat_items_chat_id", table_name="chat_items")
    op.drop_table("chat_items")
    op.drop_index("ix_chats_user_id", table_name="chats")
    op.drop_table("chats")
    op.drop_table("profiles")
    op.add_column("users", sa.Column("display_name", sa.Text(), nullable=False, server_default=""))
    op.add_column("users", sa.Column("telegram_username", sa.Text(), nullable=True))
    op.create_index("ix_users_telegram_username", "users", ["telegram_username"], unique=True)
    op.drop_index("ix_users_username", table_name="users")
    op.drop_column("users", "status")
    op.drop_column("users", "role")
    op.drop_column("users", "username")
