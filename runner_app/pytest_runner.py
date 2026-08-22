"""Ejecucion de pytest para casos seleccionados por el runner."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

from .evidence_manager import EvidenceManager
from .models import ExcelCase, ExecutionResult, ExecutionTarget, RunnerCredentials
from .paths import PROJECT_ROOT
from .pytest_status import classify_pytest_status


CompletedProcessRunner = Callable[..., subprocess.CompletedProcess[str]]


def mask_secret(text: str, secret: str) -> str:
    if not secret:
        return text or ""
    return (text or "").replace(secret, "***")


class PytestRunner:
    def __init__(
        self,
        *,
        cwd: str | Path | None = None,
        evidence_manager: EvidenceManager | None = None,
        command_runner: CompletedProcessRunner | None = None,
    ) -> None:
        self.cwd = Path(cwd or PROJECT_ROOT)
        self.evidence_manager = evidence_manager or EvidenceManager()
        self.command_runner = command_runner or subprocess.run

    def run_case(
        self,
        *,
        run_id: str,
        case: ExcelCase,
        target: ExecutionTarget,
        credentials: RunnerCredentials,
    ) -> ExecutionResult:
        module = target.module or case.module or "SIN_MODULO"
        evidence_dir = self.evidence_manager.case_dir(run_id, case, module)
        if not target.implemented or not target.test_path:
            return ExecutionResult(
                case=case,
                target=target,
                status="N/A",
                evidence_dir=evidence_dir,
                reason=target.reason or "N/A - no automatizado",
            )

        report_path = evidence_dir / "pytest_report.html"
        command = [
            sys.executable,
            "-m",
            "pytest",
            target.test_path,
            "-q",
            f"--html={report_path}",
            "--self-contained-html",
        ]
        env = self._build_env(run_id, case, module, credentials)
        completed = self.command_runner(
            command,
            cwd=str(self.cwd),
            env=env,
            capture_output=True,
            text=True,
        )
        stdout = mask_secret(completed.stdout, credentials.password)
        stderr = mask_secret(completed.stderr, credentials.password)
        status = self._status_from_pytest(completed.returncode, stdout, stderr)
        result = ExecutionResult(
            case=case,
            target=target,
            status=status,
            returncode=completed.returncode,
            stdout=stdout,
            stderr=stderr,
            evidence_dir=evidence_dir,
            reason="" if completed.returncode == 0 else "pytest retorno codigo distinto de 0",
        )
        self.evidence_manager.write_case_logs(result)
        return result

    def _build_env(
        self,
        run_id: str,
        case: ExcelCase,
        module: str,
        credentials: RunnerCredentials,
    ) -> dict[str, str]:
        env = os.environ.copy()
        env.update(
            {
                "ADMIN_USER": credentials.username,
                "ADMIN_PASS": credentials.password,
                "ADMIN_OFFICE": credentials.office,
                "CMS_BASE_URL": credentials.base_url,
                "CMS_ENTITY_CODE": credentials.entity_code,
                "CMS_ENTITY_NAME": credentials.entity_name,
                "RUN_ID": run_id,
                "CASE_ID": case.identifier,
                "MODULE_CODE": module,
            }
        )
        return env

    @staticmethod
    def _status_from_pytest(returncode: int, stdout: str, stderr: str) -> str:
        return classify_pytest_status(returncode, stdout, stderr)
