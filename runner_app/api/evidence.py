"""Endpoints de evidencias: listar, descargar screenshots, videos, reportes."""

from __future__ import annotations

import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..paths import EVIDENCE_ROOT

router = APIRouter()

ALLOWED_EVIDENCE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webm",
    ".mp4",
    ".html",
    ".txt",
}
EVIDENCE_RUN_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")


def _resolve_evidence_path(relative_path: str) -> Path:
    root = EVIDENCE_ROOT.resolve()
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Archivo no encontrado") from exc
    return candidate


def _resolve_run_directory(run_id: str) -> Path:
    if not EVIDENCE_RUN_PATTERN.fullmatch(run_id):
        raise HTTPException(status_code=404, detail="Run no encontrado")
    run_directory = _resolve_evidence_path(run_id)
    if run_directory.is_symlink():
        raise HTTPException(status_code=404, detail="Run no encontrado")
    return run_directory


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
    run_dir = _resolve_run_directory(run_id)
    evidence_root = EVIDENCE_ROOT.resolve()
    if not run_dir.exists() or not run_dir.is_dir():
        raise HTTPException(status_code=404, detail="Run no encontrado")
    files = []
    for f in run_dir.rglob("*"):
        if f.is_file() and f.suffix.lower() in ALLOWED_EVIDENCE_SUFFIXES:
            files.append({
                "name": f.name,
                "relative_path": f.relative_to(evidence_root).as_posix(),
                "size": f.stat().st_size,
                "suffix": f.suffix,
            })
    return {"run_id": run_id, "files": sorted(files, key=lambda x: x["name"])}


@router.get("/evidence/file/{relative_path:path}")
def serve_evidence_file(relative_path: str):
    full_path = _resolve_evidence_path(relative_path)
    if (
        not full_path.exists()
        or not full_path.is_file()
        or full_path.suffix.lower() not in ALLOWED_EVIDENCE_SUFFIXES
    ):
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    media_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webm": "video/webm",
        ".mp4": "video/mp4",
        ".html": "text/html",
        ".txt": "text/plain",
    }
    suffix = full_path.suffix.lower()
    return FileResponse(
        full_path,
        media_type=media_map.get(suffix, "application/octet-stream"),
        filename=full_path.name if suffix == ".html" else None,
        content_disposition_type="attachment",
    )
