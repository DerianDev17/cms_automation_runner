"""Aplicacion FastAPI del runner CMS Automation - API REST + WebSocket."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api.router import api_router
from .api.ws import router as ws_router

APP_VERSION = "2.0.0"
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
)


def _cors_origins() -> list[str]:
    configured = os.getenv("CMS_RUNNER_CORS_ORIGINS")
    if not configured:
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


def create_app() -> FastAPI:
    application = FastAPI(title="CMS Automation Runner", version=APP_VERSION)
    origins = _cors_origins()
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials="*" not in origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router)
    application.include_router(ws_router)

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": APP_VERSION}

    if FRONTEND_DIST.exists():
        application.mount(
            "/assets",
            StaticFiles(directory=FRONTEND_DIST / "assets"),
            name="assets",
        )

        @application.get("/{full_path:path}")
        async def serve_frontend(full_path: str):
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
