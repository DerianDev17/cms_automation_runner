"""Ejecutor de pasos parseados via Playwright con retry inteligente."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .paths import EVIDENCE_ROOT, PROJECT_ROOT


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

    script_content = _generate_playwright_script(steps, module_code, credentials, test_data)
    tmpdir = Path(tempfile.gettempdir()) / "cms_steps"
    tmpdir.mkdir(parents=True, exist_ok=True)
    script_path = tmpdir / f"run_{module_code.lower()}_{os.getpid()}.py"
    script_path.write_text(script_content, encoding="utf-8")

    env = os.environ.copy()
    if credentials.get("username"):
        env["ADMIN_USER"] = credentials["username"]
    if credentials.get("password"):
        env["ADMIN_PASS"] = credentials["password"]
    if credentials.get("office"):
        env["ADMIN_OFFICE"] = credentials["office"]
    env["CMS_BASE_URL"] = credentials.get("base_url", "https://atmfrontqa2.coonecta.com.ec/ExtremeWebTs")

    if test_data:
        if test_data.get("cards"):
            env["TEST_CARDS"] = test_data["cards"]
        if test_data.get("accounts"):
            env["TEST_ACCOUNTS"] = test_data["accounts"]
        if test_data.get("clients"):
            env["TEST_CLIENTS"] = test_data["clients"]

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            timeout=300,
            env=env,
            cwd=str(PROJECT_ROOT),
        )
        try:
            parsed = json.loads(result.stdout.strip().split("\n")[-1])
            normalized = _normalize_step_execution_result(parsed)
            if result.returncode != 0:
                normalized["status"] = "AUTOMATION_ERROR"
                normalized["stderr"] = result.stderr[-2000:]
            return normalized
        except (json.JSONDecodeError, IndexError):
            return {
                "status": "SCRIPT_ERROR",
                "stdout": result.stdout[-2000:],
                "stderr": result.stderr[-2000:],
                "results": [],
            }
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "results": []}
    finally:
        try:
            script_path.unlink(missing_ok=True)
        except Exception:
            pass


def _normalize_step_execution_result(parsed: dict) -> dict:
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

    normalized_results = [_normalize_step_result(item) for item in results]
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


def _normalize_step_result(item: object) -> dict:
    result = dict(item) if isinstance(item, dict) else {"status": "error", "error": "resultado invalido"}
    action = str(result.get("action", "")).lower()
    status = str(result.get("status", "")).lower()
    reason = str(result.get("reason", "")).strip().lower()

    if action == "assert" and status == "ok" and reason == "validacion manual":
        result["status"] = "failed"
        result["reason"] = "validacion automatica requerida"

    return result


def _is_bad_step(result: dict) -> bool:
    status = str(result.get("status", "")).lower()
    return status != "ok"


def _generate_playwright_script(
    steps: list[dict],
    module_code: str,
    credentials: dict,
    test_data: dict | None = None,
) -> str:
    steps_json = json.dumps(steps)
    creds_json = json.dumps(credentials)

    return f'''"""Script autogenerado por StepExecutor."""
import json, os, sys
from pathlib import Path
from datetime import datetime
from playwright.sync_api import sync_playwright

STEPS = json.loads({json.dumps(steps_json)})
CREDS = json.loads({json.dumps(creds_json)})
MODULE = "{module_code}"
BASE_URL = os.getenv("CMS_BASE_URL", "https://atmfrontqa2.coonecta.com.ec/ExtremeWebTs")

EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "evidencias"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

def click_with_retry(frame, selector, max_retries=3):
    for attempt in range(max_retries):
        try:
            btn = frame.locator(selector).first
            if btn.count() > 0 and btn.is_visible():
                btn.click(force=True)
                frame.wait_for_timeout(1000)
                return "clicked"
        except Exception as e:
            if attempt == max_retries - 1:
                return f"retry_failed: {{e}}"
            frame.wait_for_timeout(500)
    return "retry_failed"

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
    page.goto(f"{{BASE_URL}}/#/Login", wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(2000)
    page.fill('input[placeholder="Usuario"]', CREDS.get("username", ""))
    page.fill('input[placeholder="Clave"]', CREDS.get("password", ""))
    page.fill('input[placeholder="Oficina"]', CREDS.get("office", ""))
    page.locator('button[type="submit"]').first.click()
    page.wait_for_timeout(5000)

    # Abrir modulo via searchbar
    if MODULE:
        page.fill("#Sbar", MODULE.upper())
        page.click("button.searchB", force=True)
        page.wait_for_timeout(3000)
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
        value = step.get("value")
        retry = step.get("retry_on_blur", False)
        wait_ms = step.get("wait_after_ms", 500)

        try:
            if action == "fill":
                if value:
                    frame.fill(selector, value)
                    results.append({{"step": i, "action": "fill", "selector": selector, "value": value, "status": "ok", "screenshot": capturar(i, "fill", page)}})
                else:
                    results.append({{"step": i, "action": "fill", "selector": selector, "status": "skipped", "reason": "sin valor"}})

            elif action == "click":
                if retry:
                    res = click_with_retry(frame, selector)
                    status = "ok" if res == "clicked" else "failed"
                else:
                    frame.click(selector, force=True)
                    frame.wait_for_timeout(wait_ms)
                    status = "ok"
                results.append({{"step": i, "action": "click", "selector": selector, "retry": retry, "status": status, "screenshot": capturar(i, "click", page)}})

            elif action == "select":
                if value:
                    frame.locator(selector).select_option(label=value)
                    results.append({{"step": i, "action": "select", "selector": selector, "value": value, "status": "ok", "screenshot": capturar(i, "select", page)}})
                else:
                    results.append({{"step": i, "action": "select", "selector": selector, "status": "skipped", "reason": "sin valor"}})

            elif action == "navigate":
                results.append({{"step": i, "action": "navigate", "target": value or MODULE, "status": "ok", "screenshot": capturar(i, "navigate", page)}})

            elif action == "wait":
                ms = int(value or 2000)
                frame.wait_for_timeout(ms)
                results.append({{"step": i, "action": "wait", "ms": ms, "status": "ok", "screenshot": capturar(i, "wait", page)}})

            elif action == "assert":
                try:
                    if selector:
                        el = frame.locator(selector)
                        if el.count() > 0:
                            results.append({{"step": i, "action": "assert", "selector": selector, "status": "ok", "screenshot": capturar(i, "assert", page)}})
                        else:
                            results.append({{"step": i, "action": "assert", "selector": selector, "status": "failed", "reason": "elemento no encontrado"}})
                    else:
                        results.append({{"step": i, "action": "assert", "status": "failed", "reason": "validacion automatica requerida", "screenshot": capturar(i, "assert", page)}})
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
