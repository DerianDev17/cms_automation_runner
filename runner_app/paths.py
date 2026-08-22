"""Rutas operativas independientes del directorio actual del proceso."""

from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _configured_path(variable_name: str, default: Path) -> Path:
    configured = os.getenv(variable_name, "").strip()
    if not configured:
        return default.resolve()
    return Path(configured).expanduser().resolve()


EVIDENCE_ROOT = _configured_path(
    "CMS_RUNNER_EVIDENCE_DIR",
    PROJECT_ROOT / "evidencias",
)
TEST_DATA_ROOT = _configured_path(
    "CMS_RUNNER_DATA_DIR",
    PROJECT_ROOT / "tests" / "data",
)
JOB_STATE_PATH = _configured_path(
    "CMS_RUNNER_JOB_STATE_FILE",
    PROJECT_ROOT / "runtime" / "execution_jobs.json",
)
AUTOMATION_MEMORY_PATH = _configured_path(
    "CMS_RUNNER_LEARNING_FILE",
    PROJECT_ROOT / "runtime" / "automation_memory.json",
)
