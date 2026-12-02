from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import approvals, auth, projects, tasks, usage, ws
from app.core.config import get_settings
from app.core.database import init_db
from app.core.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="AI Multi-Agent System (AI MAS) - Project 1",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for prefix in ("/api/v1", "/mas/v1"):
        app.include_router(auth.router, prefix=prefix)
        app.include_router(projects.router, prefix=prefix)
        app.include_router(tasks.router, prefix=prefix)
        app.include_router(approvals.router, prefix=prefix)
        app.include_router(usage.router, prefix=prefix)
    app.include_router(ws.router)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": settings.app_name}

    return app


app = create_app()
