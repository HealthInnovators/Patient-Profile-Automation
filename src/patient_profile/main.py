"""FastAPI application entrypoint."""
from __future__ import annotations

from fastapi import FastAPI

from patient_profile.api import profiles, uploads
from patient_profile.config import settings
from patient_profile.db.session import init_db


def create_app() -> FastAPI:
    init_db()
    app = FastAPI(title="Patient Profile Automation", version="0.1.0")
    app.include_router(uploads.router, prefix=settings.api_prefix)
    app.include_router(profiles.router, prefix=settings.api_prefix)
    return app


app = create_app()
