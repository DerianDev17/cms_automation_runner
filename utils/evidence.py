"""
Helpers centralizados para captura de evidencias (screenshots, PDFs).
Evita la duplicacion de codigo en los Page Objects.
"""

from datetime import datetime
from pathlib import Path

EVIDENCE_ROOT = Path("evidencias")


def ensure_evidence_dir(subdir: str | None = None) -> Path:
    """Crea y retorna el directorio de evidencias (con subdirectorio opcional)."""
    target = EVIDENCE_ROOT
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
