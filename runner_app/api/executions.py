"""Endpoints de ejecucion de pruebas individuales o por modulo."""

from __future__ import annotations

import sys
import subprocess
import os
from typing import Annotated
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ..execution_catalog import target_for_module, test_cases_for_module
from ..execution_history import ExecutionHistoryItem, ExecutionHistoryStore
from ..pytest_runner import mask_secret
from ..pytest_status import classify_pytest_status

router = APIRouter()

HISTORY_STORE = ExecutionHistoryStore()


class CredentialsRequest(BaseModel):
    username: str = ""
    password: str = ""
    office: str = ""
    base_url: str = ""


class RunModuleRequest(BaseModel):
    module_code: str
    credentials: CredentialsRequest
    case_id: str | None = None
    test_cards: str = ""
    test_accounts: str = ""
    test_clients: str = ""


class RunModuleResponse(ExecutionHistoryItem):
    stdout: str
    stderr: str


def _new_run_id() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{timestamp}_{uuid4().hex[:8]}"


def _build_env(credentials: CredentialsRequest, run_id: str, module_code: str, test_cards: str = "", test_accounts: str = "", test_clients: str = "") -> dict[str, str]:
    env = os.environ.copy()
    env["RUN_ID"] = run_id
    env["MODULE_CODE"] = module_code

    cred_map = {
        "ADMIN_USER": credentials.username,
        "ADMIN_PASS": credentials.password,
        "ADMIN_OFFICE": credentials.office,
        "CMS_BASE_URL": credentials.base_url,
    }
    for key, val in cred_map.items():
        if val:
            env[key] = val

    data_map = {
        "TEST_CARDS": test_cards,
        "TEST_ACCOUNTS": test_accounts,
        "TEST_CLIENTS": test_clients,
    }
    for key, val in data_map.items():
        if val:
            env[key] = val

    return env


def _status_from_pytest(returncode: int, stdout: str, stderr: str) -> str:
    return classify_pytest_status(returncode, stdout, stderr)


@router.get("/executions/history")
def get_history(
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
) -> list[ExecutionHistoryItem]:
    return HISTORY_STORE.list(limit)


@router.post("/executions/run")
def run_module(req: RunModuleRequest) -> RunModuleResponse:
    module_code = req.module_code.strip().upper()
    target = target_for_module(module_code)
    if not target.implemented or not target.test_path:
        raise HTTPException(
            status_code=422,
            detail=f"Modulo {module_code or '(vacio)'} no automatizado",
        )

    pytest_target = target.test_path
    if req.case_id:
        case_ids = {case.case_id for case in test_cases_for_module(module_code)}
        if req.case_id not in case_ids:
            raise HTTPException(
                status_code=422,
                detail=f"Caso {req.case_id} no pertenece al modulo {module_code}",
            )
        pytest_target = f"{target.test_path}::{req.case_id}"

    run_id = _new_run_id()
    evidence_dir = Path("evidencias") / run_id / module_code
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report_path = evidence_dir / "pytest_report.html"

    command = [
        sys.executable, "-m", "pytest",
        pytest_target,
        "-q",
        f"--html={report_path}",
        "--self-contained-html",
    ]
    env = _build_env(req.credentials, run_id, module_code, req.test_cards, req.test_accounts, req.test_clients)
    completed = subprocess.run(command, capture_output=True, text=True, env=env)

    stdout = mask_secret(completed.stdout, req.credentials.password)
    stderr = mask_secret(completed.stderr, req.credentials.password)
    status = _status_from_pytest(completed.returncode, stdout, stderr)

    (evidence_dir / "pytest_stdout.txt").write_text(stdout, encoding="utf-8")
    (evidence_dir / "pytest_stderr.txt").write_text(stderr, encoding="utf-8")

    result = RunModuleResponse(
        run_id=run_id,
        module_code=module_code,
        status=status,
        returncode=completed.returncode,
        stdout=stdout,
        stderr=stderr,
        evidence_path=str(evidence_dir),
        timestamp=datetime.now().isoformat(),
        case_id=req.case_id,
    )
    HISTORY_STORE.record(ExecutionHistoryItem.model_validate(result.model_dump()))
    return result


@router.post("/executions/run-batch")
def run_batch(modules: list[RunModuleRequest]) -> dict[str, object]:
    results: list[RunModuleResponse | dict[str, str]] = []
    for m in modules:
        try:
            r = run_module(m)
            results.append(r)
        except HTTPException as exc:
            results.append({
                "module_code": m.module_code,
                "status": "ERROR",
                "error": str(exc.detail),
            })
        except Exception as e:
            results.append({"module_code": m.module_code, "status": "ERROR", "error": str(e)})
    return {"total": len(modules), "results": results}
