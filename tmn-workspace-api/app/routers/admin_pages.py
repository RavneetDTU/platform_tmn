from __future__ import annotations

import logging
import secrets
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import settings
from app.constants import (
    LANGUAGES,
    PROVINCES,
    SECTOR_LABELS,
    SECTORS,
    TASK_TYPE_LABELS,
    TASK_TYPES,
    USER_STATUSES,
)
from app.db import get_db
from app.security import admin_session_ok, create_admin_session_token
from app.services import admin_data

logger = logging.getLogger("tmn")

router = APIRouter(tags=["admin-html"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[1] / "templates")
)
COOKIE = "tmn_admin"
STATUS_LABELS = {
    "under_review": "Under review",
    "approved": "Approved",
    "on_hold": "On hold",
    "new": "New",
    "sent_to_vetting": "Sent to vetting",
    "vetted": "Vetted",
    "rejected": "Rejected",
    "contacted": "Contacted",
    "closed": "Closed",
}


def _eq(left: str, right: str) -> bool:
    return secrets.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def _logged_in(request: Request) -> bool:
    token = request.cookies.get(COOKIE) or ""
    return bool(token) and admin_session_ok(token)


def _guard(request: Request) -> Optional[RedirectResponse]:
    if _logged_in(request):
        return None
    if request.headers.get("hx-request"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")
    return RedirectResponse("/admin/login", status_code=303)


def _render(request: Request, name: str, context: dict, code: int = 200):
    return templates.TemplateResponse(request, name, context, status_code=code)


def _shell(db: Session, active: str) -> dict:
    return {
        "active": active,
        "nav_payments": admin_data.new_payment_count(db),
        "sector_labels": SECTOR_LABELS,
        "task_type_labels": TASK_TYPE_LABELS,
        "status_labels": STATUS_LABELS,
    }


def _view_user(row: dict) -> dict:
    sectors = ", ".join(SECTOR_LABELS.get(item, item) for item in row.get("sectors") or [])
    work = row.get("work") or ""
    parts = [part for part in (sectors, work) if part]
    language = row.get("first_language") or ""
    level = row.get("writing_level") or ""
    lang_parts = [part for part in (language, level) if part]
    row = dict(row)
    row["sector_work"] = " · ".join(parts)
    row["language_level"] = " · ".join(lang_parts)
    row["status_label"] = STATUS_LABELS.get(row.get("status"), row.get("status"))
    return row


@router.get("/admin/login")
def login_page(request: Request, error: Optional[str] = None):
    if _logged_in(request):
        return RedirectResponse("/admin/users", status_code=303)
    return _render(request, "admin/login.html", {"error": error})


@router.post("/admin/login")
async def login_submit(request: Request):
    form = await request.form()
    email = str(form.get("email") or "")
    password = str(form.get("password") or "")
    expected_email = (settings.admin_email or "").strip().lower()
    expected_password = settings.admin_password or ""
    ok = False
    if expected_email and expected_password:
        ok = _eq(email.strip().lower(), expected_email) and _eq(password, expected_password)
    if not ok:
        logger.info("admin login failed")
        return _render(
            request, "admin/login.html", {"error": "Email or password is wrong"}, code=401
        )
    logger.info("admin session started")
    response = RedirectResponse("/admin/users", status_code=303)
    response.set_cookie(
        COOKIE,
        create_admin_session_token(),
        httponly=True,
        samesite="lax",
        max_age=12 * 60 * 60,
        path="/",
    )
    return response


@router.post("/admin/logout")
def logout() -> RedirectResponse:
    response = RedirectResponse("/admin/login", status_code=303)
    response.delete_cookie(COOKIE, path="/")
    return response


@router.get("/admin")
def admin_home(request: Request):
    guard = _guard(request)
    if guard:
        return guard
    return RedirectResponse("/admin/users", status_code=303)


@router.get("/admin/users")
def users_page(
    request: Request,
    language: Optional[str] = None,
    sector: Optional[str] = None,
    status_filter: Optional[str] = None,
    province: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    guard = _guard(request)
    if guard:
        return guard
    # The public query name is status. Map it explicitly so it does not clash.
    status_value = request.query_params.get("status") or status_filter
    users = [
        _view_user(row)
        for row in admin_data.list_users(
            db,
            language=language or None,
            sector=sector or None,
            status=status_value or None,
            province=province or None,
            q=q or None,
        )
    ]
    context = _shell(db, "users")
    context.update(
        {
            "stats": admin_data.user_stats(db),
            "users": users,
            "languages": LANGUAGES,
            "sectors": SECTORS,
            "provinces": PROVINCES,
            "statuses": USER_STATUSES,
            "filters": {
                "language": language or "",
                "sector": sector or "",
                "status": status_value or "",
                "province": province or "",
                "q": q or "",
            },
        }
    )
    return _render(request, "admin/users.html", context)


def _user_action(request: Request, user_id: uuid.UUID, new_status: str, db: Session):
    guard = _guard(request)
    if guard:
        return guard
    try:
        admin_data.set_user_status(db, user_id, new_status)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if request.headers.get("hx-request"):
        rows = admin_data.list_users(db)
        match = next((row for row in rows if row["id"] == str(user_id)), None)
        if match is None:
            return Response(status_code=204)
        return _render(request, "admin/user_row.html", {"user": _view_user(match)})
    return RedirectResponse("/admin/users", status_code=303)


@router.post("/admin/users/{user_id}/approve")
def users_approve(user_id: uuid.UUID, request: Request, db: Session = Depends(get_db)):
    return _user_action(request, user_id, "approved", db)


@router.post("/admin/users/{user_id}/hold")
def users_hold(user_id: uuid.UUID, request: Request, db: Session = Depends(get_db)):
    return _user_action(request, user_id, "on_hold", db)


@router.get("/admin/tasks")
def tasks_page(request: Request, db: Session = Depends(get_db)):
    guard = _guard(request)
    if guard:
        return guard
    raw = request.query_params.getlist("usernames")
    preset = []
    for value in raw:
        for part in value.split(","):
            name = part.strip().lstrip("@")
            if name:
                preset.append(name)
    context = _shell(db, "tasks")
    context.update(
        {
            "batches": admin_data.list_batches(db),
            "task_types": TASK_TYPES,
            "sectors": SECTORS,
            "languages": LANGUAGES,
            "preset_usernames": preset,
            "error": request.query_params.get("error") or "",
            "created": request.query_params.get("created") or "",
        }
    )
    return _render(request, "admin/tasks.html", context)


@router.post("/admin/tasks")
async def tasks_create(request: Request, db: Session = Depends(get_db)):
    guard = _guard(request)
    if guard:
        return guard
    from sqlalchemy import select

    from app.models import User
    from app.routers.admin_api import ingest_batch_form

    admin = db.execute(
        select(User).where(User.role == "admin").order_by(User.created_at.asc())
    ).scalars().first()
    if admin is None:
        admin = User(email=settings.admin_email or None, username="admin", role="admin", status="approved")
        db.add(admin)
        db.flush()
    form = await request.form()
    try:
        result = await ingest_batch_form(form, admin, db)
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, str) else "Could not create tasks"
        return RedirectResponse(
            "/admin/tasks?error={0}".format(detail.replace(" ", "+")), status_code=303
        )
    return RedirectResponse(
        "/admin/tasks?created={0}".format(result["task_count"]), status_code=303
    )


@router.get("/admin/submissions")
def submissions_page(
    request: Request,
    source: Optional[str] = None,
    sector: Optional[str] = None,
    task_type: Optional[str] = None,
    status_filter: Optional[str] = None,
    username: Optional[str] = None,
    db: Session = Depends(get_db),
):
    guard = _guard(request)
    if guard:
        return guard
    type_value = request.query_params.get("type") or task_type
    status_value = request.query_params.get("status") or status_filter
    rows = admin_data.list_submissions(
        db,
        source=source or None,
        sector=sector or None,
        task_type=type_value or None,
        status=status_value or None,
        username=username or None,
    )
    for row in rows:
        text = (row.get("output_text") or row.get("source_text") or "").strip()
        row["preview"] = text[:180]
        row["type_label"] = TASK_TYPE_LABELS.get(row.get("task_type"), row.get("task_type"))
        row["sector_label"] = SECTOR_LABELS.get(row.get("sector"), row.get("sector"))
        row["status_label"] = STATUS_LABELS.get(row.get("status"), row.get("status"))
        if row.get("vetting_score") is not None and row.get("status") == "vetted":
            row["status_label"] = "Vetted · {0}/5".format(row["vetting_score"])
    context = _shell(db, "submissions")
    context.update(
        {
            "rows": rows,
            "sectors": SECTORS,
            "task_types": TASK_TYPES,
            "filters": {
                "source": source or "",
                "sector": sector or "",
                "type": type_value or "",
                "status": status_value or "",
                "username": username or "",
            },
        }
    )
    return _render(request, "admin/submissions.html", context)


@router.post("/admin/submissions/send")
async def submissions_send(request: Request, db: Session = Depends(get_db)):
    guard = _guard(request)
    if guard:
        return guard
    form = await request.form()
    selected = form.getlist("item") if hasattr(form, "getlist") else []
    grouped = {"chat": [], "task": []}
    for value in selected:
        if ":" not in value:
            continue
        source, raw_id = value.split(":", 1)
        if source not in grouped:
            continue
        try:
            grouped[source].append(uuid.UUID(raw_id))
        except ValueError:
            continue
    for source, ids in grouped.items():
        if not ids:
            continue
        try:
            admin_data.send_to_vetting(db, ids, source)
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return RedirectResponse("/admin/submissions", status_code=303)


@router.get("/admin/submissions/export")
def submissions_export(
    request: Request,
    format: str = "csv",
    db: Session = Depends(get_db),
):
    guard = _guard(request)
    if guard:
        return guard
    if format not in ("csv", "jsonl"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="format must be csv or jsonl")
    rows = admin_data.list_submissions(
        db,
        source=request.query_params.get("source"),
        sector=request.query_params.get("sector"),
        task_type=request.query_params.get("type"),
        status=request.query_params.get("status"),
        username=request.query_params.get("username"),
    )
    body, media, filename = admin_data.render_export(rows, format)
    return Response(
        content=body,
        media_type=media,
        headers={"Content-Disposition": 'attachment; filename="{0}"'.format(filename)},
    )


@router.get("/admin/payments")
def payments_page(request: Request, db: Session = Depends(get_db)):
    guard = _guard(request)
    if guard:
        return guard
    context = _shell(db, "payments")
    context["payments"] = admin_data.list_payment_requests(db)
    return _render(request, "admin/payments.html", context)


@router.post("/admin/payments/{payment_id}")
async def payments_update(payment_id: uuid.UUID, request: Request, db: Session = Depends(get_db)):
    guard = _guard(request)
    if guard:
        return guard
    from app.models import PaymentRequest

    form = await request.form()
    new_status = str(form.get("status") or "")
    if new_status not in ("new", "contacted", "closed"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
    row = db.get(PaymentRequest, payment_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment request not found")
    row.status = new_status
    db.flush()
    logger.info("admin payment status id=%s status=%s", row.id, row.status)
    return RedirectResponse("/admin/payments", status_code=303)
