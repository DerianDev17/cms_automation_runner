"""Parser inteligente de pasos desde descripciones en espanol (Excel)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import ClassVar


@dataclass
class ActionStep:
    action: str          # fill | click | select | navigate | assert | wait
    selector: str | None = None
    value: str | None = None
    frame_name: str | None = None
    retry_on_blur: bool = False
    wait_after_ms: int = 500
    description: str = ""


# --- Diccionarios de parseo ---

CLICK_KEYWORDS: list[str] = [
    "hacer clic en", "hacer click en", "clic en", "click en",
    "presionar", "oprimir", "pulsar", "dar clic en", "seleccionar",
    "elegir", "escoger", "marcar",
]

FILL_KEYWORDS: list[str] = [
    "ingresar", "digitar", "escribir", "poner", "introducir",
    "llenar", "colocar", "teclear",
]

SELECT_KEYWORDS: list[str] = [
    "seleccionar la opcion", "elegir la opcion", "escoger la opcion",
    "seleccionar opcion", "seleccionar el", "cambiar a",
]

VALIDATE_KEYWORDS: list[str] = [
    "validar", "verificar", "confirmar", "comprobar",
    "asegurar", "constatar",
]

WAIT_KEYWORDS: list[str] = [
    "esperar", "aguardar",
]

NAVIGATE_KEYWORDS: list[str] = [
    "ingresar al modulo", "abrir el modulo", "navegar a",
    "ir al modulo", "acceder al modulo",
]

# --- Mapeo nombre comun → selectores ---

ELEMENT_MAP: ClassVar[dict[str, str]] = {
    "buscar":         "#ctl00_maincontent_BtnBuscar, #ctl00_maincontent_BtnConsultar, button:has-text('Buscar'), input[value='Buscar']",
    "consultar":      "#ctl00_maincontent_BtnConsultar, button:has-text('Consultar'), input[value='Consultar']",
    "imprimir":       "#ctl00_maincontent_BtnImprimir, input[value='Imprimir'], button:has-text('Imprimir')",
    "aceptar":        "#ctl00_maincontent_BtnAceptar, input[value='Aceptar']",
    "continuar":      "#ctl00_maincontent_BtnContinuar, input[value='Continuar'], button:has-text('Continuar')",
    "exportar":       "#ctl00_maincontent_BtnExportar, input[value='Exportar Excel'], button:has-text('Exportar')",
    "procesar":       "#ctl00_maincontent_BtnProcesar, input[value='Procesar']",
    "activar":        "#ctl00_maincontent_BtnActivar, input[value='Activar']",
    "desbloquear":    "#ctl00_maincontent_BtnDesbloquear, input[value='Desbloquear']",
    "renovar":        "#ctl00_maincontent_BtnRenovar, input[value='Renovar']",
    "entregar":       "#ctl00_maincontent_BtnEntregar, input[value='Entregar']",
    "recibir":        "#ctl00_maincontent_BtnRecibir, input[value='Recibir']",
    "emitir":         "#ctl00_maincontent_BtnEmitir, input[value='Emitir']",
    "reponer":        "#ctl00_maincontent_BtnReponer, input[value='Reponer']",
    "cambiar clave":  "#ctl00_maincontent_BtnCambiar, input[value='Cambiar Clave']",
    "tarjeta":        "#ctl00_maincontent_TxtNumeroTarjeta, #ctl00_maincontent_TxtTarjeta",
    "cedula":         "#ctl00_maincontent_TxtIdentificacion, input[placeholder*='edula']",
    "fecha inicio":   "#ctl00_maincontent_FecInicial, #ctl00_maincontent_TxtFechaDesde",
    "fecha fin":      "#ctl00_maincontent_FecFinal, #ctl00_maincontent_TxtFechaHasta",
    "fecha emision":  "#ctl00_maincontent_GMFechaEmision, #ctl00_maincontent_FecEmision",
    "oficina":        "#ctl00_maincontent_CboOficina, #ctl00_maincontent_CboTipoOficina",
    "modelo":         "#ctl00_maincontent_CboModelo",
    "bin":            "#ctl00_maincontent_CboBines, #ctl00_maincontent_TxtBIN",
    "producto":       "#ctl00_maincontent_CboProducto",
    "motivo":         "#ctl00_maincontent_CboMotivo, #ctl00_maincontent_CboMotivos",
    "estado":         "#ctl00_maincontent_CboEstado",
    "proceso":        "#ctl00_maincontent_CboProceso",
    "opcion":         "#ctl00_maincontent_CboOpcion",
    "lote":           "#ctl00_maincontent_CboLote",
}

# --- Patrones de extraccion ---

CARD_PATTERN = re.compile(r"\b(\d{16,19})\b")
ID_PATTERN = re.compile(r"\b(\d{10})\b")
DATE_PATTERN = re.compile(r"(\d{4}/\d{2}/\d{2}|\d{2}/\d{2}/\d{4})")
MODULE_PATTERN = re.compile(r"\b(CM\d{2,3}|CMA\d|CMB\d|CMC\d|MD\d{2}|WS\d{2})\b", re.IGNORECASE)
TIMEOUT_PATTERN = re.compile(r"(\d+)\s*(segundos|seg|segundo|minutos|min|minuto)")


def _normalize(text: str) -> str:
    return text.strip().lower()


def _extract_value(text: str) -> str | None:
    card = CARD_PATTERN.search(text)
    if card:
        return card.group(1)
    cid = ID_PATTERN.search(text)
    if cid:
        return cid.group(1)
    date = DATE_PATTERN.search(text)
    if date:
        return date.group(1)
    return None


def _split_steps(description: str) -> list[str]:
    lines: list[str] = []
    for line in description.strip().split("\n"):
        line = line.strip()
        if not line or len(line) < 3:
            continue
        lines.append(re.sub(r"^\d+[.)]\s*", "", line))
    if not lines:
        return [description.strip()]
    return lines


def _detect_action(step_text: str) -> tuple[str, str | None]:
    lower = _normalize(step_text)

    for kw in NAVIGATE_KEYWORDS:
        if lower.startswith(kw):
            return ("navigate", None)

    for kw in FILL_KEYWORDS:
        if kw in lower:
            return ("fill", _extract_value(step_text))

    for kw in SELECT_KEYWORDS:
        if kw in lower:
            val = _extract_value(step_text)
            return ("select", val)

    for kw in CLICK_KEYWORDS:
        if kw in lower:
            val = _extract_value(step_text)
            return ("click", val)

    for kw in VALIDATE_KEYWORDS:
        if kw in lower:
            return ("assert", None)

    for kw in WAIT_KEYWORDS:
        if kw in lower:
            tm = TIMEOUT_PATTERN.search(lower)
            if tm:
                seconds = int(tm.group(1))
                if "min" in tm.group(2):
                    seconds *= 60
                return ("wait", str(seconds * 1000))
            return ("wait", "2000")

    # Heuristic: si tiene numero de tarjeta, es fill
    card = CARD_PATTERN.search(step_text)
    if card:
        return ("fill", card.group(1))

    # Si menciona un boton/elemento, es click
    for name in ELEMENT_MAP:
        if name in lower:
            return ("click", None)

    return ("click", None)


def _map_element_name(step_text: str) -> str:
    lower = _normalize(step_text)
    best_selector = "#ctl00_maincontent_BtnImprimir"
    for name, sel in ELEMENT_MAP.items():
        if name in lower:
            return sel
    return best_selector


def _get_retry_on_blur(action: str, step_text: str) -> bool:
    """Marca pasos de click en Buscar/Consultar como retry por el problema
    del blur en la tarjeta."""
    lower = _normalize(step_text)
    if action != "click":
        return False
    retry_targets = ["buscar", "consultar", "imprimir"]
    return any(t in lower for t in retry_targets)


def parse_description(description: str, module_code: str = "") -> list[ActionStep]:
    """Convierte una descripcion en texto libre a una lista de ActionStep.

    Ejemplo:
       "1. Ingresar tarjeta 4232160000000001\\n2. Hacer clic en Buscar\\n3. Hacer clic en Imprimir"
    """
    if not description or not description.strip():
        return []

    steps = _split_steps(description)
    parsed: list[ActionStep] = []

    for step_text in steps:
        lower = _normalize(step_text)
        action, auto_value = _detect_action(step_text)
        selector = _map_element_name(step_text)
        frame = f"iframe_{module_code}" if module_code else None
        retry = _get_retry_on_blur(action, step_text)

        # Extraer numero de modulo si es navigate
        value = auto_value
        if action == "navigate":
            mod = MODULE_PATTERN.search(step_text)
            if mod:
                value = mod.group(1).upper()

        parsed.append(ActionStep(
            action=action,
            selector=selector,
            value=value,
            frame_name=frame,
            retry_on_blur=retry,
            wait_after_ms=500 if action != "wait" else 0,
            description=step_text[:120],
        ))

    return parsed


def parse_to_dict(description: str, module_code: str = "") -> list[dict]:
    return [
        {
            "action": s.action,
            "selector": s.selector,
            "value": s.value,
            "frame_name": s.frame_name,
            "retry_on_blur": s.retry_on_blur,
            "wait_after_ms": s.wait_after_ms,
            "description": s.description,
        }
        for s in parse_description(description, module_code)
    ]
