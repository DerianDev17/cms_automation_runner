"""Aplicacion FastAPI del runner CMS Automation - API REST + WebSocket."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .api.router import api_router
from .api.ws import router as ws_router

app = FastAPI(title="CMS Automation Runner", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(ws_router)

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@app.get("/health")
def health():
    return {"status": "ok", "version": "2.0.0"}


if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        index = FRONTEND_DIST / "index.html"
        if index.exists():
            return FileResponse(index)
        return {"message": "Frontend no disponible. Ejecuta npm run build en frontend/"}
else:

    @app.get("/")
    async def fallback():
        return {
            "message": "CMS Automation Runner API v2.0.0",
            "docs": "/docs",
            "frontend": "Ejecuta 'npm run dev' en frontend/ para la UI",
        }
