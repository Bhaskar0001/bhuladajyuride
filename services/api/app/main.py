from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.db import check_db_readiness
from app.core.errors import register_exception_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BHULADAJYU RIDE API",
        version="0.1.0",
        docs_url="/docs" if settings.app_env == "development" else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {
            "status": "ok",
            "checked_at": datetime.now(UTC).isoformat(),
        }

    @app.get("/readyz")
    def readyz() -> JSONResponse:
        ok, _err_kind = check_db_readiness()
        payload = {
            "status": "ok" if ok else "degraded",
            "checked_at": datetime.now(UTC).isoformat(),
        }
        return JSONResponse(status_code=200 if ok else 503, content=payload)

    @app.get("/v1/config/public")
    def public_config() -> dict[str, object]:
        cfg = get_settings()
        return {
            "shared_seat_enabled": cfg.shared_seat_enabled,
            "support_phone": cfg.support_phone or None,
            "policy_version": cfg.policy_version or None,
        }

    return app


app = create_app()
