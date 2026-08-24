"""Ejecutor de pasos parseados via Playwright con retry inteligente."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from .execution_history import ExecutionHistoryItem, ExecutionHistoryStore
from .execution_settings import ExecutionSettings
from .paths import EVIDENCE_ROOT, PROJECT_ROOT
from .process_control import process_group_options, terminate_process_tree
from .execution_runner import (
    collect_sensitive_values,
    mask_sensitive_text,
    new_run_id,
)


STEP_EXECUTION_TIMEOUT_SECONDS = 300
logger = logging.getLogger(__name__)


def execute_steps_via_pytest(
    steps: list[dict],
    module_code: str,
    credentials: dict,
    test_data: dict | None = None,
) -> dict:
    """Ejecuta pasos parseados lanzando un script Playwright via subprocess.

    Retorna {status, results: [{step, status, screenshot, error}]}
    """
    if not steps:
        return {"status": "NO_STEPS", "results": []}

    run_id = new_run_id()
    script_content = _generate_playwright_script(steps, module_code)
    tmpdir = Path(tempfile.gettempdir()) / "cms_steps"
    tmpdir.mkdir(parents=True, exist_ok=True)
    safe_module = "".join(char for char in module_code.lower() if char.isalnum() or char in "-_")
    normalized_module = safe_module.upper() or "STEPS"
    evidence_directory = EVIDENCE_ROOT / run_id / normalized_module
    script_path = tmpdir / f"run_{safe_module or 'module'}_{os.getpid()}_{uuid4().hex}.py"
    script_path.write_text(script_content, encoding="utf-8")

    env = os.environ.copy()
    if credentials.get("username"):
        env["ADMIN_USER"] = credentials["username"]
    if credentials.get("password"):
        env["ADMIN_PASS"] = credentials["password"]
    if credentials.get("office"):
        env["ADMIN_OFFICE"] = credentials["office"]
    env["CMS_BASE_URL"] = (
        credentials.get("base_url")
        or os.getenv("CMS_BASE_URL")
        or "https://atmfrontqa2.coonecta.com.ec/ExtremeWebTs"
    )
    env["CMS_RUNNER_EVIDENCE_DIR"] = str(evidence_directory)

    if test_data:
        if test_data.get("cards"):
            env["TEST_CARDS"] = test_data["cards"]
        if test_data.get("accounts"):
            env["TEST_ACCOUNTS"] = test_data["accounts"]
        if test_data.get("clients"):
            env["TEST_CLIENTS"] = test_data["clients"]

    sensitive_values = collect_sensitive_values(
        credentials.get("username", ""),
        credentials.get("password", ""),
        (test_data or {}).get("cards", ""),
        (test_data or {}).get("accounts", ""),
        (test_data or {}).get("clients", ""),
    )

    try:
        process = subprocess.Popen(
            [sys.executable, str(script_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            cwd=str(PROJECT_ROOT),
            **process_group_options(),
        )
        try:
            stdout, stderr = process.communicate(
                timeout=STEP_EXECUTION_TIMEOUT_SECONDS
            )
        except subprocess.TimeoutExpired:
            terminate_process_tree(process)
            process.communicate()
            return _finalize_step_execution(
                {"status": "TIMEOUT", "results": []},
                run_id=run_id,
                module_code=normalized_module,
                evidence_directory=evidence_directory,
                returncode=(
                    process.returncode if process.returncode is not None else -1
                ),
            )

        try:
            parsed = json.loads(stdout.strip().split("\n")[-1])
            normalized = _normalize_step_execution_result(parsed, steps)
            if process.returncode != 0:
                normalized["status"] = "AUTOMATION_ERROR"
                normalized["stderr"] = _mask_output(
                    stderr[-2000:], sensitive_values
                )
            masked = _mask_sensitive_values(normalized, sensitive_values)
            safe_result = (
                masked
                if isinstance(masked, dict)
                else {"status": "SCRIPT_ERROR", "results": []}
            )
            return _finalize_step_execution(
                safe_result,
                run_id=run_id,
                module_code=normalized_module,
                evidence_directory=evidence_directory,
                returncode=(
                    process.returncode if process.returncode is not None else -1
                ),
            )
        except (json.JSONDecodeError, IndexError):
            return _finalize_step_execution(
                {
                    "status": "SCRIPT_ERROR",
                    "stdout": _mask_output(stdout[-2000:], sensitive_values),
                    "stderr": _mask_output(stderr[-2000:], sensitive_values),
                    "results": [],
                },
                run_id=run_id,
                module_code=normalized_module,
                evidence_directory=evidence_directory,
                returncode=(
                    process.returncode if process.returncode is not None else -1
                ),
            )
    finally:
        try:
            script_path.unlink(missing_ok=True)
        except Exception:
            pass


def _finalize_step_execution(
    result: dict,
    *,
    run_id: str,
    module_code: str,
    evidence_directory: Path,
    returncode: int,
) -> dict:
    finalized = dict(result)
    finalized["run_id"] = run_id
    finalized["evidence_path"] = str(evidence_directory)
    try:
        settings = ExecutionSettings.from_environment()
        history_store = ExecutionHistoryStore(
            evidence_root=EVIDENCE_ROOT,
            max_runs=settings.max_evidence_runs,
        )
        history_store.record(
            ExecutionHistoryItem(
                run_id=run_id,
                module_code=module_code,
                status=str(finalized.get("status", "SCRIPT_ERROR")),
                returncode=returncode,
                evidence_path=str(evidence_directory),
                timestamp=datetime.now().isoformat(),
                case_id="automation-assistant",
            )
        )
    except OSError:
        logger.exception(
            "No se pudo registrar la evidencia del asistente %s",
            run_id,
        )
    return finalized


def _normalize_step_execution_result(
    parsed: dict,
    expected_steps: list[dict] | None = None,
) -> dict:
    """Impide que una ejecucion interactiva quede aprobada con pasos incompletos."""
    if not isinstance(parsed, dict):
        return {"status": "SCRIPT_ERROR", "results": []}

    normalized = dict(parsed)
    results = normalized.get("results")
    if not isinstance(results, list):
        normalized["status"] = "AUTOMATION_ERROR"
        normalized["results"] = []
        normalized["reason"] = "sin resultados de pasos"
        return normalized

    normalized_results = [
        _normalize_step_result(
            item,
            expected_steps[index]
            if expected_steps is not None and index < len(expected_steps)
            else None,
        )
        for index, item in enumerate(results)
    ]
    normalized["results"] = normalized_results

    if not normalized_results:
        normalized["status"] = "AUTOMATION_ERROR"
        normalized["reason"] = "sin resultados de pasos"
        return normalized

    if any(_is_bad_step(item) for item in normalized_results):
        normalized["status"] = "AUTOMATION_ERROR"
        return normalized

    normalized["status"] = "COMPLETO"
    return normalized


def _normalize_step_result(item: object, expected_step: dict | None = None) -> dict:
    result = dict(item) if isinstance(item, dict) else {"status": "error", "error": "resultado invalido"}
    action = str(result.get("action", "")).lower()
    status = str(result.get("status", "")).lower()
    reason = str(result.get("reason", "")).strip().lower()

    expected_action = str((expected_step or {}).get("action", action)).lower()
    expected_selector = (expected_step or {}).get("selector")
    expected_target = (expected_step or {}).get("target")
    if expected_action == "manual":
        result["status"] = "failed"
        result["reason"] = "paso manual requiere definición específica"
        return result
    if expected_action == "assert" and not (expected_selector or expected_target):
        result["status"] = "failed"
        result["reason"] = "selector u objetivo de validacion requerido"
        return result

    if action == "assert" and status == "ok" and reason == "validacion manual":
        result["status"] = "failed"
        result["reason"] = "validacion automatica requerida"

    return result


def _is_bad_step(result: dict) -> bool:
    status = str(result.get("status", "")).lower()
    return status != "ok"


def _mask_output(text: str, sensitive_values: tuple[str, ...]) -> str:
    return mask_sensitive_text(text, sensitive_values)


def _mask_sensitive_values(
    value: object,
    sensitive_values: tuple[str, ...],
) -> object:
    if isinstance(value, str):
        return _mask_output(value, sensitive_values)
    if isinstance(value, list):
        return [_mask_sensitive_values(item, sensitive_values) for item in value]
    if isinstance(value, dict):
        return {
            key: _mask_sensitive_values(item, sensitive_values)
            for key, item in value.items()
        }
    return value


def _generate_playwright_script(
    steps: list[dict],
    module_code: str,
) -> str:
    steps_json = json.dumps(steps, ensure_ascii=False)
    module_json = json.dumps(module_code, ensure_ascii=False)

    return f'''"""Script autogenerado por StepExecutor."""
import json, os, sys
from pathlib import Path
from datetime import datetime
from playwright.sync_api import sync_playwright
from runner_app.semantic_locator import resolve_step_locator

STEPS = json.loads({json.dumps(steps_json)})
CREDS = {{
    "username": os.getenv("ADMIN_USER", ""),
    "password": os.getenv("ADMIN_PASS", ""),
    "office": os.getenv("ADMIN_OFFICE", ""),
}}
MODULE = {module_json}
BASE_URL = os.getenv("CMS_BASE_URL", "https://atmfrontqa2.coonecta.com.ec/ExtremeWebTs")

EVIDENCE_DIR = Path(os.environ["CMS_RUNNER_EVIDENCE_DIR"])
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

def capturar(step_num, label, page):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = EVIDENCE_DIR / f"step_{{step_num:02d}}_{{label}}_{{ts}}.png"
    page.screenshot(path=str(path), full_page=True)
    return str(path)

results = []
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        args=['--ignore-certificate-errors', '--reduce-security-for-testing',
              '--allow-insecure-localhost', '--disable-features=CertificateTransparencyEnforcement']
    )
    page = browser.new_page(viewport={{"width": 1366, "height": 768}})

    # Login
    page.goto(f"{{BASE_URL}}/#/Login", wait_until="domcontentloaded", timeout=30000)
    page.fill('input[placeholder="Usuario"]', CREDS.get("username", ""))
    page.fill('input[placeholder="Clave"]', CREDS.get("password", ""))
    page.fill('input[placeholder="Oficina"]', CREDS.get("office", ""))
    page.locator('button[type="submit"]').first.click()
    page.locator("#Sbar").wait_for(state="visible", timeout=30000)

    # Abrir modulo via searchbar
    if MODULE:
        page.fill("#Sbar", MODULE.upper())
        page.click("button.searchB")
        frame_sel = f"iframe[name='iframe_{{MODULE.upper()}}']"
        try:
            page.wait_for_selector(frame_sel, timeout=15000)
        except Exception:
            pass

    # Obtener frame
    try:
        iframe_el = page.wait_for_selector(f"iframe[name='iframe_{{MODULE.upper()}}']", timeout=10000)
        frame = iframe_el.content_frame()
        if not frame:
            frame = page
    except Exception:
        frame = page

    for i, step in enumerate(STEPS, 1):
        action = step.get("action", "click")
        selector = step.get("selector", "")
        target = step.get("target")
        value = step.get("value")
        retry = step.get("retry_on_blur", False)
        wait_ms = int(step.get("wait_after_ms", 0) or 0)

        try:
            if action == "fill":
                if value:
                    locator = resolve_step_locator(frame, action=action, selector=selector, target=target)
                    locator.fill(value)
                    if wait_ms:
                        frame.wait_for_timeout(wait_ms)
                    results.append({{"step": i, "action": "fill", "selector": selector, "target": target, "value": value, "status": "ok", "screenshot": capturar(i, "fill", page)}})
                else:
                    results.append({{"step": i, "action": "fill", "selector": selector, "status": "skipped", "reason": "sin valor"}})

            elif action == "click":
                locator = resolve_step_locator(frame, action=action, selector=selector, target=target)
                locator.click(timeout=15000)
                if wait_ms:
                    frame.wait_for_timeout(wait_ms)
                results.append({{"step": i, "action": "click", "selector": selector, "target": target, "retry": retry, "status": "ok", "screenshot": capturar(i, "click", page)}})

            elif action == "select":
                if value:
                    locator = resolve_step_locator(frame, action=action, selector=selector, target=target)
                    locator.select_option(label=value)
                    if wait_ms:
                        frame.wait_for_timeout(wait_ms)
                    results.append({{"step": i, "action": "select", "selector": selector, "target": target, "value": value, "status": "ok", "screenshot": capturar(i, "select", page)}})
                else:
                    results.append({{"step": i, "action": "select", "selector": selector, "status": "skipped", "reason": "sin valor"}})

            elif action == "navigate":
                results.append({{"step": i, "action": "navigate", "target": value or MODULE, "status": "ok", "screenshot": capturar(i, "navigate", page)}})

            elif action == "wait":
                ms = int(value or 2000)
                frame.wait_for_timeout(ms)
                results.append({{"step": i, "action": "wait", "ms": ms, "status": "ok", "screenshot": capturar(i, "wait", page)}})

            elif action == "capture":
                results.append({{"step": i, "action": "capture", "status": "ok", "screenshot": capturar(i, "capture", page)}})

            elif action == "manual":
                results.append({{"step": i, "action": "manual", "status": "failed", "reason": "paso manual requiere definición específica", "screenshot": capturar(i, "manual", page)}})

            elif action == "assert":
                try:
                    locator = resolve_step_locator(frame, action=action, selector=selector, target=target)
                    locator.wait_for(state="visible", timeout=15000)
                    results.append({{"step": i, "action": "assert", "selector": selector, "target": target, "status": "ok", "screenshot": capturar(i, "assert", page)}})
                except Exception as e:
                    results.append({{"step": i, "action": "assert", "status": "failed", "reason": str(e)[:200]}})

            else:
                results.append({{"step": i, "action": action, "status": "skipped", "reason": "accion desconocida"}})

        except Exception as e:
            results.append({{"step": i, "action": action, "selector": selector, "status": "error", "error": str(e)[:200], "screenshot": capturar(i, "error", page)}})

    browser.close()

final_status = "COMPLETO" if results and all(r.get("status") == "ok" for r in results) else "AUTOMATION_ERROR"
print(json.dumps({{"status": final_status, "results": results}}))
'''
