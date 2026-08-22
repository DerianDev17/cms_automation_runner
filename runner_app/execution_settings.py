"""Configuracion validada de capacidad y tiempo del motor de ejecuciones."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionSettings:
    max_concurrent_jobs: int = 2
    max_pending_jobs: int = 10
    timeout_seconds: int = 1_800
    max_evidence_runs: int = 100

    @classmethod
    def from_environment(cls) -> "ExecutionSettings":
        settings = cls(
            max_concurrent_jobs=_integer_environment(
                "CMS_RUNNER_MAX_CONCURRENT_JOBS", 2
            ),
            max_pending_jobs=_integer_environment(
                "CMS_RUNNER_MAX_PENDING_JOBS", 10
            ),
            timeout_seconds=_integer_environment(
                "CMS_RUNNER_EXECUTION_TIMEOUT_SECONDS", 1_800
            ),
            max_evidence_runs=_integer_environment(
                "CMS_RUNNER_MAX_EVIDENCE_RUNS", 100
            ),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not 1 <= self.max_concurrent_jobs <= 8:
            raise RuntimeError(
                "CMS_RUNNER_MAX_CONCURRENT_JOBS debe estar entre 1 y 8"
            )
        if not self.max_concurrent_jobs <= self.max_pending_jobs <= 100:
            raise RuntimeError(
                "CMS_RUNNER_MAX_PENDING_JOBS debe estar entre el limite concurrente y 100"
            )
        if not 60 <= self.timeout_seconds <= 14_400:
            raise RuntimeError(
                "CMS_RUNNER_EXECUTION_TIMEOUT_SECONDS debe estar entre 60 y 14400"
            )
        if not 10 <= self.max_evidence_runs <= 10_000:
            raise RuntimeError(
                "CMS_RUNNER_MAX_EVIDENCE_RUNS debe estar entre 10 y 10000"
            )


def _integer_environment(name: str, default: int) -> int:
    raw_value = os.getenv(name, str(default))
    try:
        return int(raw_value)
    except ValueError as error:
        raise RuntimeError(f"{name} debe ser un numero entero") from error
