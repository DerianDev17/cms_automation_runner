"""Endpoints de evidencias: listar, descargar screenshots, videos, reportes."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()

EVIDENCE_ROOT = Path("evidencias")


@router.get("/evidence/runs")
def list_runs():
    if not EVIDENCE_ROOT.exists():
        return []
    runs = []
    for d in sorted(EVIDENCE_ROOT.iterdir(), reverse=True):
        if d.is_dir() and not d.name.startswith("."):
            summary_file = d / "summary.json"
            runs.append({
                "run_id": d.name,
                "has_summary": summary_file.exists(),
            })
    return runs[:20]


@router.get("/evidence/{run_id}")
def list_evidence(run_id: str):
    run_dir = EVIDENCE_ROOT / run_id
    if not run_dir.exists():
        raise HTTPException(status_code=404, detail="Run no encontrado")
    files = []
    for f in run_dir.rglob("*"):
        if f.is_file() and f.suffix in {".png", ".jpg", ".webm", ".mp4", ".html", ".txt"}:
            files.append({
                "name": f.name,
                "relative_path": str(f.relative_to(EVIDENCE_ROOT)),
                "size": f.stat().st_size,
                "suffix": f.suffix,
            })
    return {"run_id": run_id, "files": sorted(files, key=lambda x: x["name"])}


@router.get("/evidence/file/{relative_path:path}")
def serve_evidence_file(relative_path: str):
    full_path = EVIDENCE_ROOT / relative_path
    if not full_path.exists() or not full_path.is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    media_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".webm": "video/webm",
        ".mp4": "video/mp4",
        ".html": "text/html",
        ".txt": "text/plain",
    }
    return FileResponse(full_path, media_type=media_map.get(full_path.suffix, "application/octet-stream"))
