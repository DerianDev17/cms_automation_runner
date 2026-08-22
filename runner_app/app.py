"""Aplicacion FastAPI del runner CMS Automation."""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api.auth import router as auth_router
from .api.router import api_router
from .http_limits import MAX_REQUEST_BODY_BYTES, RequestBodyLimitMiddleware
from .paths import PROJECT_ROOT
from .readiness import readiness_status
from .security import (
    RunnerSecurityMiddleware,
    RunnerSecuritySettings,
    SecurityHeadersMiddleware,
    has_valid_runner_token,
)

APP_VERSION = "2.0.0"
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
)


def _cors_origins(settings: RunnerSecuritySettings) -> list[str]:
    configured = os.getenv("CMS_RUNNER_CORS_ORIGINS")
    if not configured:
        if settings.is_production:
            return []
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


def create_app(
    security_settings: RunnerSecuritySettings | None = None,
    *,
    max_request_body_bytes: int = MAX_REQUEST_BODY_BYTES,
) -> FastAPI:
    settings = security_settings or RunnerSecuritySettings.from_environment()
    settings.validate()
    application = FastAPI(
        title="CMS Automation Runner",
        version=APP_VERSION,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    application.state.security_settings = settings
    application.add_middleware(
        RequestBodyLimitMiddleware,
        max_bytes=max_request_body_bytes,
    )
    application.add_middleware(
        RunnerSecurityMiddleware,
        settings=settings,
    )
    origins = _cors_origins(settings)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials="*" not in origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(
        SecurityHeadersMiddleware,
        enable_hsts=settings.is_production,
    )

    application.include_router(auth_router)
    application.include_router(api_router)

    @application.get("/health")
    def health(request: Request) -> dict[str, str | bool]:
        return {
            "status": "ok",
            "version": APP_VERSION,
            "environment": settings.environment,
            "auth_required": settings.is_auth_required,
            "authenticated": has_valid_runner_token(request, settings),
        }

    @application.get("/health/ready")
    def ready() -> dict[str, object]:
        status_payload = readiness_status()
        if status_payload["status"] != "ready":
            raise HTTPException(status_code=503, detail=status_payload)
        return status_payload

    if FRONTEND_DIST.exists():
        application.mount(
            "/assets",
            StaticFiles(directory=FRONTEND_DIST / "assets"),
            name="assets",
        )

        @application.get("/{full_path:path}")
        async def serve_frontend(full_path: str):
            if (
                full_path == "api"
                or full_path.startswith("api/")
                or full_path == "auth"
                or full_path.startswith("auth/")
                or full_path in {"docs", "redoc", "openapi.json"}
            ):
                raise HTTPException(status_code=404, detail="Ruta no encontrada")
            index = FRONTEND_DIST / "index.html"
            if index.exists():
                return FileResponse(index)
            return {
                "message": "Frontend no disponible. Ejecuta npm run build en frontend/"
            }
    else:

        @application.get("/")
        async def fallback() -> dict[str, str]:
            return {
                "message": f"CMS Automation Runner API v{APP_VERSION}",
                "docs": "/docs",
                "frontend": "Ejecuta 'npm run dev' en frontend/ para la UI",
            }

    return application


app = create_app()
