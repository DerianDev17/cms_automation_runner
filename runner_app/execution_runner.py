"""Preparacion y cierre centralizados de ejecuciones pytest."""

from __future__ import annotations

import json
import os
import re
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
from .process_control import process_group_options, terminate_process_tree
from .pytest_status import classify_pytest_status


ProcessFactory = Callable[..., subprocess.Popen[str]]
MAX_API_OUTPUT_CHARS = 12_000
SENSITIVE_TOKEN_SPLIT = re.compile(r"[,;|:\r\n]+")


class ExecutionValidationError(ValueError):
    """Error esperado cuando el modulo o caso solicitado no es ejecutable."""


def mask_secret(text: str, secret: str) -> str:
    """Oculta una credencial en cualquier salida persistida o devuelta."""
    if not secret:
        return text or ""
    return (text or "").replace(secret, "***")


def collect_sensitive_values(*raw_values: str) -> tuple[str, ...]:
    """Normaliza secretos y datos de prueba que no deben aparecer en salidas."""
    values: set[str] = set()
    for raw_value in raw_values:
        normalized = (raw_value or "").strip()
        if not normalized:
            continue
        if len(normalized) <= 2_048:
            values.add(normalized)
        values.update(
            token.strip()
            for token in SENSITIVE_TOKEN_SPLIT.split(normalized)
            if len(token.strip()) >= 4
        )
    return tuple(sorted(values, key=len, reverse=True))


def mask_sensitive_text(text: str, sensitive_values: tuple[str, ...]) -> str:
    masked = text or ""
    for sensitive_value in sensitive_values:
        masked = mask_secret(masked, sensitive_value)
        escaped_value = json.dumps(sensitive_value, ensure_ascii=False)[1:-1]
        if escaped_value != sensitive_value:
            masked = mask_secret(masked, escaped_value)
    return masked


def truncate_api_output(text: str, limit: int = MAX_API_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    marker = "\n... salida truncada; revisa la evidencia completa ...\n"
    available = max(limit - len(marker), 0)
    head_length = available // 2
    tail_length = available - head_length
    return f"{text[:head_length]}{marker}{text[-tail_length:]}"


@dataclass(frozen=True)
class PreparedExecution:
    run_id: str
    module_code: str
    case_id: str | None
    evidence_dir: Path
    command: list[str]
    env: dict[str, str]
    password: str
    sensitive_values: tuple[str, ...]
    timeout_seconds: int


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


def prepare_execution(
    req: RunModuleRequest,
    *,
    timeout_seconds: int = 1_800,
) -> PreparedExecution:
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
        sensitive_values=collect_sensitive_values(
            req.credentials.username,
            req.credentials.password,
            req.test_cards,
            req.test_accounts,
            req.test_clients,
        ),
        timeout_seconds=timeout_seconds,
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
    prepared.evidence_dir.mkdir(parents=True, exist_ok=True)
    safe_stdout = mask_sensitive_text(stdout, prepared.sensitive_values)
    safe_stderr = mask_sensitive_text(stderr, prepared.sensitive_values)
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
        stdout=truncate_api_output(safe_stdout),
        stderr=truncate_api_output(safe_stderr),
        evidence_path=str(prepared.evidence_dir),
        timestamp=datetime.now().isoformat(),
        case_id=prepared.case_id,
    )
    history_store.record(ExecutionHistoryItem.model_validate(result.model_dump()))
    return result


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
        **process_group_options(),
    )
    on_process(process)
    timed_out = False
    try:
        stdout, stderr = process.communicate(timeout=prepared.timeout_seconds)
    except subprocess.TimeoutExpired:
        timed_out = True
        terminate_process_tree(process)
        stdout, stderr = process.communicate()
        stderr = (
            f"{stderr}\nLa ejecucion supero el tiempo maximo permitido."
        ).strip()
    was_cancelled = is_cancel_requested()
    return finish_execution(
        prepared,
        returncode=process.returncode if process.returncode is not None else -1,
        stdout=stdout,
        stderr=stderr,
        history_store=history_store,
        status_override=(
            "CANCELLED" if was_cancelled else "TIMEOUT" if timed_out else None
        ),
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
