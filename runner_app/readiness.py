"""Comprobaciones operativas para aceptar automatizaciones."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright

from .paths import EVIDENCE_ROOT, PROJECT_ROOT


FRONTEND_INDEX = PROJECT_ROOT / "frontend" / "dist" / "index.html"


@lru_cache(maxsize=1)
def playwright_browser_executable() -> Path | None:
    """Resuelve una vez la ruta esperada del navegador de Playwright."""
    playwright = None
    try:
        playwright = sync_playwright().start()
        return Path(playwright.chromium.executable_path)
    except Exception:
        return None
    finally:
        if playwright is not None:
            playwright.stop()


def browser_executable_available() -> bool:
    """Comprueba el archivo en cada llamada para detectar instalaciones en caliente."""
    executable = playwright_browser_executable()
    return executable is not None and executable.is_file()


def evidence_storage_writable(evidence_root: Path = EVIDENCE_ROOT) -> bool:
    probe = evidence_root / f".readiness-{uuid4().hex}.tmp"
    try:
        evidence_root.mkdir(parents=True, exist_ok=True)
        probe.write_bytes(b"")
        return True
    except OSError:
        return False
    finally:
        try:
            probe.unlink(missing_ok=True)
        except OSError:
            pass


def readiness_status(
    *,
    frontend_index: Path = FRONTEND_INDEX,
    evidence_root: Path = EVIDENCE_ROOT,
    browser_checker: Callable[[], bool] = browser_executable_available,
) -> dict[str, object]:
    checks = {
        "frontend": frontend_index.is_file(),
        "evidence_storage": evidence_storage_writable(evidence_root),
        "playwright_browser": browser_checker(),
    }
    return {
        "status": "ready" if all(checks.values()) else "not_ready",
        "checks": checks,
    }
