"""Preparacion y cierre centralizados de ejecuciones pytest."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from .execution_catalog import target_for_module, test_cases_for_module
from .execution_history import ExecutionHistoryItem, ExecutionHistoryStore
from .execution_models import RunModuleRequest, RunModuleResponse
from .paths import EVIDENCE_ROOT, PROJECT_ROOT
from .pytest_runner import mask_secret
from .pytest_status import classify_pytest_status


CompletedProcessRunner = Callable[..., subprocess.CompletedProcess[str]]
ProcessFactory = Callable[..., subprocess.Popen[str]]


class ExecutionValidationError(ValueError):
    """Error esperado cuando el modulo o caso solicitado no es ejecutable."""


@dataclass(frozen=True)
class PreparedExecution:
    run_id: str
    module_code: str
    case_id: str | None
    evidence_dir: Path
    command: list[str]
    env: dict[str, str]
    password: str


def new_run_id() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{timestamp}_{uuid4().hex[:8]}"


def build_env(req: RunModuleRequest, run_id: str, module_code: str) -> dict[str, str]:
    env = os.environ.copy()
    env["RUN_ID"] = run_id
    env["MODULE_CODE"] = module_code

    values = {
        "ADMIN_USER": req.credentials.username,
        "ADMIN_PASS": req.credentials.password,
        "ADMIN_OFFICE": req.credentials.office,
        "CMS_BASE_URL": req.credentials.base_url,
        "TEST_CARDS": req.test_cards,
        "TEST_ACCOUNTS": req.test_accounts,
        "TEST_CLIENTS": req.test_clients,
    }
    for key, value in values.items():
        if value:
            env[key] = value
    return env


def prepare_execution(req: RunModuleRequest) -> PreparedExecution:
    module_code = req.module_code.strip().upper()
    target = target_for_module(module_code)
    if not target.implemented or not target.test_path:
        raise ExecutionValidationError(
            f"Modulo {module_code or '(vacio)'} no automatizado"
        )

    pytest_target = target.test_path
    if req.case_id:
        case_ids = {case.case_id for case in test_cases_for_module(module_code)}
        if req.case_id not in case_ids:
            raise ExecutionValidationError(
                f"Caso {req.case_id} no pertenece al modulo {module_code}"
            )
        pytest_target = f"{target.test_path}::{req.case_id}"

    run_id = new_run_id()
    evidence_dir = EVIDENCE_ROOT / run_id / module_code
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report_path = evidence_dir / "pytest_report.html"
    command = [
        sys.executable,
        "-m",
        "pytest",
        pytest_target,
        "-q",
        f"--html={report_path}",
        "--self-contained-html",
    ]
    return PreparedExecution(
        run_id=run_id,
        module_code=module_code,
        case_id=req.case_id,
        evidence_dir=evidence_dir,
        command=command,
        env=build_env(req, run_id, module_code),
        password=req.credentials.password,
    )


def finish_execution(
    prepared: PreparedExecution,
    *,
    returncode: int,
    stdout: str,
    stderr: str,
    history_store: ExecutionHistoryStore,
    status_override: str | None = None,
) -> RunModuleResponse:
    safe_stdout = mask_secret(stdout, prepared.password)
    safe_stderr = mask_secret(stderr, prepared.password)
    status = status_override or classify_pytest_status(
        returncode, safe_stdout, safe_stderr
    )

    (prepared.evidence_dir / "pytest_stdout.txt").write_text(
        safe_stdout, encoding="utf-8"
    )
    (prepared.evidence_dir / "pytest_stderr.txt").write_text(
        safe_stderr, encoding="utf-8"
    )

    result = RunModuleResponse(
        run_id=prepared.run_id,
        module_code=prepared.module_code,
        status=status,
        returncode=returncode,
        stdout=safe_stdout,
        stderr=safe_stderr,
        evidence_path=str(prepared.evidence_dir),
        timestamp=datetime.now().isoformat(),
        case_id=prepared.case_id,
    )
    history_store.record(ExecutionHistoryItem.model_validate(result.model_dump()))
    return result


def run_prepared_execution(
    prepared: PreparedExecution,
    *,
    history_store: ExecutionHistoryStore,
    command_runner: CompletedProcessRunner = subprocess.run,
) -> RunModuleResponse:
    completed = command_runner(
        prepared.command,
        capture_output=True,
        text=True,
        env=prepared.env,
        cwd=str(PROJECT_ROOT),
    )
    return finish_execution(
        prepared,
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        history_store=history_store,
    )


def run_cancellable_execution(
    prepared: PreparedExecution,
    *,
    history_store: ExecutionHistoryStore,
    process_factory: ProcessFactory,
    on_process: Callable[[subprocess.Popen[str]], None],
    is_cancel_requested: Callable[[], bool],
) -> RunModuleResponse:
    process = process_factory(
        prepared.command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=prepared.env,
        cwd=str(PROJECT_ROOT),
    )
    on_process(process)
    if is_cancel_requested() and process.poll() is None:
        process.terminate()
    stdout, stderr = process.communicate()
    was_cancelled = is_cancel_requested()
    return finish_execution(
        prepared,
        returncode=process.returncode if process.returncode is not None else -1,
        stdout=stdout,
        stderr=stderr,
        history_store=history_store,
        status_override="CANCELLED" if was_cancelled else None,
    )


def cancel_prepared_execution(
    prepared: PreparedExecution,
    *,
    history_store: ExecutionHistoryStore,
) -> RunModuleResponse:
    return finish_execution(
        prepared,
        returncode=-1,
        stdout="",
        stderr="Ejecucion cancelada antes de iniciar.",
        history_store=history_store,
        status_override="CANCELLED",
    )
