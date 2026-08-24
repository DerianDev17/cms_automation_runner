"""Politicas de seguridad para ejecuciones E2E contra el CMS real."""

from __future__ import annotations


MUTATING_MARKERS = frozenset(
    {
        "cm01",
        "cm02",
        "cm03",
        "cm04",
        "cm07",
        "cm08",
        "cm10",
        "cm11",
        "cm13",
        "cm63",
        "cm70",
        "cm86",
        "cmb7",
        "cmc2",
    }
)

_TRUTHY = frozenset({"1", "true", "yes", "on"})


def mutation_guard_reason(marker_names: set[str], enabled_value: str) -> str | None:
    """Retorna la razon de bloqueo para un caso transaccional no habilitado."""
    affected = sorted(MUTATING_MARKERS.intersection(marker_names))
    if not affected:
        return None
    if (enabled_value or "").strip().casefold() in _TRUTHY:
        return None
    module_code = affected[0].upper()
    return (
        f"{module_code} cambia estado en el CMS. Defina CMS_ALLOW_MUTATIONS=1 "
        "y proporcione datos QA explicitos para habilitarlo."
    )
