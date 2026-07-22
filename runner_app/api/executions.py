"""Endpoints de ejecucion de pruebas individuales o por modulo."""

from __future__ import annotations

import sys
import subprocess
import os
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from runner_app.pytest_status import classify_pytest_status

router = APIRouter()

EXECUTION_HISTORY: list[dict] = []


class RunModuleRequest(BaseModel):
    module_code: str
    test_path: str
    credentials: dict
    test_cards: str = ""
    test_accounts: str = ""
    test_clients: str = ""


class RunModuleResponse(BaseModel):
    run_id: str
    module_code: str
    status: str
    stdout: str
    stderr: str
    evidence_path: str | None = None


def _build_env(credentials: dict, run_id: str, module_code: str, test_cards: str = "", test_accounts: str = "", test_clients: str = "") -> dict:
    env = os.environ.copy()
    env["RUN_ID"] = run_id
    env["MODULE_CODE"] = module_code

    cred_map = {
        "ADMIN_USER": credentials.get("username", ""),
        "ADMIN_PASS": credentials.get("password", ""),
        "ADMIN_OFFICE": credentials.get("office", ""),
        "CMS_BASE_URL": credentials.get("base_url", ""),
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


def _mask_secret(text: str, secret: str) -> str:
    if not secret:
        return text or ""
    return (text or "").replace(secret, "***")


def _status_from_pytest(returncode: int, stdout: str, stderr: str) -> str:
    return classify_pytest_status(returncode, stdout, stderr)


@router.get("/executions/history")
def get_history(limit: int = 20):
    return EXECUTION_HISTORY[-limit:]


@router.post("/executions/run")
def run_module(req: RunModuleRequest) -> RunModuleResponse:
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    evidence_dir = Path("evidencias") / run_id / req.module_code
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report_path = evidence_dir / "pytest_report.html"

    command = [
        sys.executable, "-m", "pytest",
        req.test_path,
        "-q",
        f"--html={report_path}",
        "--self-contained-html",
    ]
    env = _build_env(req.credentials, run_id, req.module_code, req.test_cards, req.test_accounts, req.test_clients)
    completed = subprocess.run(command, capture_output=True, text=True, env=env)

    password = req.credentials.get("password", "")
    stdout = _mask_secret(completed.stdout, password)
    stderr = _mask_secret(completed.stderr, password)
    status = _status_from_pytest(completed.returncode, stdout, stderr)

    (evidence_dir / "pytest_stdout.txt").write_text(stdout, encoding="utf-8")
    (evidence_dir / "pytest_stderr.txt").write_text(stderr, encoding="utf-8")

    result = {
        "run_id": run_id,
        "module_code": req.module_code,
        "status": status,
        "returncode": completed.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "evidence_path": str(evidence_dir),
        "timestamp": datetime.now().isoformat(),
    }
    EXECUTION_HISTORY.append(result)
    return result


@router.post("/executions/run-batch")
def run_batch(modules: list[RunModuleRequest]):
    results = []
    for m in modules:
        try:
            r = run_module(m)
            results.append(r)
        except Exception as e:
            results.append({"module_code": m.module_code, "status": "ERROR", "error": str(e)})
    return {"total": len(modules), "results": results}
