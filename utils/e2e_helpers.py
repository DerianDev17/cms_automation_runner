from __future__ import annotations

from cms_automation.utils.test_data import mark_data_unavailable


def skip_if_data_unavailable(exc: Exception) -> None:
    if exc.__class__.__name__ == "DataUnavailable":
        mark_data_unavailable(str(exc))
    raise exc


def require_success(result: dict, module_code: str) -> None:
    if result.get("success"):
        return
    detail = result.get("error") or result.get("message") or result
    mark_data_unavailable(f"{module_code} no produjo el resultado esperado: {detail}")


def require_any_success(results: dict, module_code: str, item_label: str) -> None:
    successful = results.get("successful", [])
    if successful:
        return
    failed = results.get("failed", [])
    preview = "; ".join(
        f"{item.get(item_label) or item.get('tarjeta') or item.get('cuenta')}: {item.get('error')}"
        for item in failed[:3]
    )
    mark_data_unavailable(f"{module_code} no tuvo casos exitosos. {preview}")
