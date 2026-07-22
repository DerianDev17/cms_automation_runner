"""Clasificacion estricta de resultados pytest para el runner."""

from __future__ import annotations

import re


def classify_pytest_status(returncode: int, stdout: str, stderr: str) -> str:
    """Convierte la salida de pytest en un estado de negocio del runner.

    La regla importante es conservadora: un returncode 0 no basta. Para marcar
    COMPLETO debe existir evidencia textual de al menos un test pasado y ningun
    resultado parcial como skipped/xfail/xpass.
    """
    combined = f"{stdout or ''}\n{stderr or ''}".lower()

    if "datos de prueba no disponibles" in combined:
        return "DATA_INVALID"
    if "ha ocurrido un error" in combined:
        return "APP_ERROR"

    if returncode != 0:
        return "AUTOMATION_ERROR"

    if "no tests ran" in combined or "collected 0 items" in combined:
        return "AUTOMATION_ERROR"

    passed = _summary_count(combined, "passed")
    skipped = _summary_count(combined, "skipped")
    failed = _summary_count(combined, "failed")
    errors = _summary_count(combined, "error") + _summary_count(combined, "errors")
    xfailed = _summary_count(combined, "xfailed")
    xpassed = _summary_count(combined, "xpassed")

    if failed or errors:
        return "AUTOMATION_ERROR"
    if skipped or xfailed or xpassed:
        return "SKIPPED"
    if passed > 0:
        return "COMPLETO"

    return "AUTOMATION_ERROR"


def _summary_count(text: str, word: str) -> int:
    total = 0
    for match in re.finditer(rf"\b(\d+)\s+{re.escape(word)}\b", text):
        total += int(match.group(1))
    return total
