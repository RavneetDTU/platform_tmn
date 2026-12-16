# TMN Platform API

FastAPI backend for TranslateMe Network: OTP + JWT, contributor profiles, chat workspace, task batches, R2 uploads, payments, admin (JSON + HTML), and vetting hand-off.

Python 3.12 in Docker (3.11+). Application code is written to run on Python 3.9+ (`from __future__ import annotations`).

## Stack

FastAPI + Uvicorn, SQLAlchemy 2, Alembic, Pydantic v2, Postgres, boto3 (Cloudflare R2).

## Health checks

Render (and local probes) should hit **`GET /health`** at the root, with no `/v1` prefix:

```json
{"ok": true}
```

The same payload is also served at **`GET /v1/health`**.

`GET /health`, `GET /v1/config`, and `POST /v1/auth/*` are public. `POST /v1/vetting/callback` uses `X-Vetting-Secret`. Every other `/v1` route requires `Authorization: Bearer <access_token>`. Admin HTML at `/admin` uses `ADMIN_EMAIL` and `ADMIN_PASSWORD`.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
# set DATABASE_URL and JWT_SECRET
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Postgres is required. The task picker uses `SELECT ... FOR UPDATE SKIP LOCKED`, which SQLite does not support.

## Environment

See `.env.example`. Config is environment-only (no config files besides `.env` for local convenience).

| Variable | Notes |
| --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://...` |
| `JWT_SECRET` | HMAC secret for access tokens |
| `CLIENT_ORIGIN` | Allowed CORS origin |
| `CHAT_WORKSPACE_ENABLED` | When false, `POST /v1/chats` is rejected |
| `R2_*` | Cloudflare R2 credentials for presigned uploads |
| `SMTP_*` | Optional; console mailer is used when unset |
| `VETTING_API_URL` | JSONL hand-off. Empty still marks rows sent and stores a fake batch id |
| `VETTING_CALLBACK_SECRET` | Shared secret for `POST /v1/vetting/callback` |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | HTML admin login at `/admin/login` |
| `OTP_DEBUG_CODE` | Accept this OTP in tests/dev; leave empty in prod |
| `ACCESS_TOKEN_MINUTES` | Default `1440` (1 day) |
| `REFRESH_TOKEN_DAYS` | Default `30` |
| `TASK_ASSIGNMENT_MINUTES` | Pool claim hold. Default `15` |
| `UPLOAD_MAX_BYTES` | Default 10 MB |

JWT only. `X-Telegram-Username` is not accepted. New users are `contributor` / `under_review` until onboarding sets a username and an admin approves them.

Product spec: `docs/SPEC.md`. Task file format: `docs/TASK_FORMAT.md`.

## Docker

```bash
docker compose up --build
```

The API listens on `0.0.0.0:${PORT:-8000}`. Postgres is the `postgres` service.

## Seed

```bash
python scripts/seed.py
```

Creates `admin@translateme.network` (`admin`, approved, role admin), contributor `sipho_n`, and 20 isiZulu tasks (8 assigned to `sipho_n`, 12 in the open pool). HTML admin login still uses `ADMIN_EMAIL` and `ADMIN_PASSWORD`.

```bash
python scripts/seed_tasks.py path/to/tasks.csv
```

## Tests

Tests require a real Postgres URL in `DATABASE_URL`. R2 is mocked; boto3 is not called.

```bash
export DATABASE_URL=postgresql+psycopg://tmn:tmn@127.0.0.1:5432/tmn_test
export JWT_SECRET=test-jwt-secret-tmn
pip install -r requirements-dev.txt
pytest
```

If `DATABASE_URL` is unset, pytest skips rather than falling back to SQLite.

## Docker / Render

The image binds `0.0.0.0:$PORT` (Render injects `PORT`). Start command runs `alembic upgrade head` then Uvicorn. Blueprint: `render.yaml` (Oregon, starter, Docker runtime, health check `/health`, no disk). Set secret env vars in the Render dashboard (`sync: false`).
