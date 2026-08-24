"""
Helpers centralizados para captura de evidencias (screenshots, PDFs).
Evita la duplicacion de codigo en los Page Objects.
"""

import os
from datetime import datetime
from pathlib import Path

EVIDENCE_ROOT = Path("evidencias")


def resolve_evidence_root() -> Path:
    """Resuelve la carpeta activa y la aisla por ejecucion del runner."""
    configured_root = os.getenv("CMS_RUNNER_EVIDENCE_DIR", "").strip()
    target = Path(configured_root).expanduser() if configured_root else EVIDENCE_ROOT

    run_id = os.getenv("RUN_ID", "").strip()
    if not run_id:
        return target

    target /= run_id
    module_code = os.getenv("MODULE_CODE", "").strip()
    if module_code:
        target /= module_code
    return target


def ensure_evidence_dir(subdir: str | None = None) -> Path:
    """Crea y retorna el directorio de evidencias (con subdirectorio opcional)."""
    target = resolve_evidence_root()
    if subdir:
        target = target / subdir
    target.mkdir(parents=True, exist_ok=True)
    return target


def evidence_path(filename: str, *, subdir: str | None = None) -> Path:
    """Retorna una ruta completa dentro del directorio de evidencias."""
    return ensure_evidence_dir(subdir) / filename


def timestamped_filename(prefix: str, extension: str = "png") -> str:
    """Genera un nombre de archivo con timestamp: {prefix}_{YYYYMMDD_HHMMSS_ff}.{ext}"""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return f"{prefix}_{ts}.{extension}"


def capture_screenshot(page, filename: str, *, full_page: bool = True, subdir: str | None = None) -> str:
    """Toma un screenshot y lo guarda en evidencias. Retorna la ruta absoluta."""
    path = evidence_path(filename, subdir=subdir)
    page.screenshot(path=str(path), full_page=full_page)
    return str(path)
