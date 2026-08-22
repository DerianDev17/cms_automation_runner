"""Retencion acotada de ejecuciones completadas."""

from __future__ import annotations

import logging
import re
import shutil
from pathlib import Path


RUN_DIRECTORY_PATTERN = re.compile(r"^\d{8}_\d{6}(?:_[0-9a-f]{8})?$")
logger = logging.getLogger(__name__)


def prune_completed_evidence_runs(root: Path, max_runs: int) -> list[str]:
    """Elimina solo ejecuciones antiguas, completas y contenidas en la raiz."""
    if max_runs < 1 or not root.exists() or not root.is_dir():
        return []

    resolved_root = root.resolve()
    completed_runs: list[Path] = []
    for candidate in root.iterdir():
        if (
            not candidate.is_dir()
            or candidate.is_symlink()
            or not RUN_DIRECTORY_PATTERN.fullmatch(candidate.name)
            or not (candidate / "summary.json").is_file()
        ):
            continue
        resolved_candidate = candidate.resolve()
        try:
            resolved_candidate.relative_to(resolved_root)
        except ValueError:
            continue
        completed_runs.append(resolved_candidate)

    completed_runs.sort(key=lambda path: path.name, reverse=True)
    removed: list[str] = []
    for run_directory in completed_runs[max_runs:]:
        try:
            shutil.rmtree(run_directory)
            removed.append(run_directory.name)
        except FileNotFoundError:
            continue
        except OSError:
            logger.warning(
                "No se pudo retirar la evidencia antigua %s",
                run_directory.name,
                exc_info=True,
            )
    return removed
