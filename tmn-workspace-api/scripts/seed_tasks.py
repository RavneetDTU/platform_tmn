#!/usr/bin/env python3
"""Load an open-pool batch from a CSV or JSON task file.

See docs/TASK_FORMAT.md. Creates the batch under the admin user when one exists.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.models import User  # noqa: E402
from app.services.batch_files import BatchError, create_batch  # noqa: E402


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python scripts/seed_tasks.py <file.csv|file.json>", file=sys.stderr)
        raise SystemExit(2)
    path = Path(sys.argv[1])
    if not path.exists():
        raise SystemExit("File not found: {0}".format(path))
    db = SessionLocal()
    try:
        admin = db.execute(select(User).where(User.role == "admin").limit(1)).scalar_one_or_none()
        if admin is None:
            raise SystemExit("Create an admin first: python scripts/seed.py")
        batch = create_batch(
            db,
            admin_id=admin.id,
            name=path.stem,
            task_type="translate",
            sector="education",
            language="isiZulu",
            instructions="Write the isiZulu version.",
            assign_mode="open_pool",
            usernames=[],
            due_date=None,
            answers_needed=1,
            filename=path.name,
            file_bytes=path.read_bytes(),
        )
        db.commit()
    except BatchError as exc:
        db.rollback()
        raise SystemExit(str(exc))
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    print("seeded batch {0}".format(batch.id))


if __name__ == "__main__":
    main()
