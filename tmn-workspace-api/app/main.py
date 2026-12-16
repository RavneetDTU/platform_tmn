from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    admin_api,
    admin_pages,
    auth,
    chats,
    config as config_router,
    health,
    languages,
    me,
    payment_requests,
    tasks,
    uploads,
    vetting,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tmn")
logger.info("starting tmn-platform-api")

app = FastAPI(title="TMN Platform API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.client_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(health.router, prefix="/v1")
app.include_router(config_router.router, prefix="/v1")
app.include_router(auth.router, prefix="/v1")
app.include_router(languages.router, prefix="/v1")
app.include_router(me.router, prefix="/v1")
app.include_router(uploads.router, prefix="/v1")
app.include_router(chats.router, prefix="/v1")
app.include_router(tasks.router, prefix="/v1")
app.include_router(payment_requests.router, prefix="/v1")
app.include_router(admin_api.router, prefix="/v1")
app.include_router(vetting.router, prefix="/v1")
app.include_router(admin_pages.router)
