"""Thin standalone app for local development and tests. Production mounts `stip.router` in the
shared host instead.

    uv run uvicorn app:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import stip
from stip.config import get_settings


def create_app() -> FastAPI:
    s = get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        stip.startup()
        yield
        stip.shutdown()

    app = FastAPI(title="Stip API (standalone)", lifespan=lifespan,
                  docs_url=None if s.is_production else "/stip/docs",
                  openapi_url=None if s.is_production else "/stip/openapi.json")
    origins = s.list_of(s.cors_origins)
    if origins:  # only if the site's form posts cross-origin instead of through the /api rewrite
        app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST", "OPTIONS"],
                           allow_headers=["Content-Type"])
    app.include_router(stip.router)
    return app


app = create_app()
