"""Parser inteligente de pasos desde descripciones en espanol (Excel)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ActionStep:
    action: str  # fill | click | select | navigate | assert | wait | capture | manual
    selector: str | None = None
    target: str | None = None
    value: str | None = None
    frame_name: str | None = None
    retry_on_blur: bool = False
    wait_after_ms: int = 0
    description: str = ""


# --- Diccionarios de parseo ---

CLICK_KEYWORDS: list[str] = [
    "hacer clic en", "hacer click en", "clic en", "click en",
    "presionar", "oprimir", "pulsar", "dar clic en", "marcar",
    "guardar", "generar", "ejecutar", "solicitar", "salir",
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
    "fecha de emision": "#ctl00_maincontent_GMFechaEmision, #ctl00_maincontent_FecEmision",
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
QUOTE_PATTERN = re.compile(r"['\"]([^'\"]{1,120})['\"]")
CLICK_TARGET_PATTERN = re.compile(
    r"(?:hacer\s+(?:clic|click)\s+en|dar\s+clic\s+en|presionar|oprimir|pulsar)"
    r"\s+(?:el\s+bot[oó]n\s+)?['\"]?([^'\",.;]+)",
    re.IGNORECASE,
)
FILL_TARGET_PATTERN = re.compile(
    r"(?:ingresar|digitar|escribir|poner|introducir|llenar|colocar|teclear)"
    r"\s+(?:en\s+el\s+campo\s+)?(.+)",
    re.IGNORECASE,
)
SCREEN_TARGET_PATTERN = re.compile(
    r"(?:la\s+)?pantalla\s+([^,.;]+)",
    re.IGNORECASE,
)
DIRECT_CLICK_TARGETS = {
    "guardar": "Guardar",
    "confirmar la accion": "Confirmar",
    "confirmar la solicitud": "Confirmar",
    "generar": "Generar",
    "ejecutar": "Ejecutar",
    "solicitar": "Solicitar",
    "salir": "Salir",
}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )


def _clean_target(value: str) -> str | None:
    cleaned = value.strip().strip("'\" ")
    cleaned = re.sub(
        r"^(?:el|la|los|las|un|una|bot[oó]n|campo)\s+",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.split(
        r"\s+(?:o\s+usar|para|haciendo|a\s+solicitar)\b",
        cleaned,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    cleaned = re.sub(
        r"\s+(?:espec[ií]fic[oa]|desead[oa]|requerid[oa])$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = cleaned.strip(" :-")
    return cleaned[:120] or None


def _extract_select_value(text: str) -> str | None:
    normalized = _normalize(text)
    quoted = QUOTE_PATTERN.findall(text)
    if len(quoted) == 1 and " o " not in normalized:
        return quoted[0].strip()

    if " o " in normalized or "(" in text:
        return _extract_value(text)
    option_match = re.search(
        r"\bopci[oó]n\s+([^,.;]+)",
        text,
        flags=re.IGNORECASE,
    )
    if option_match:
        return _clean_target(option_match.group(1))
    return _extract_value(text)


def _extract_semantic_target(
    step_text: str,
    action: str,
    selector: str | None,
) -> str | None:
    if selector:
        return None

    normalized = _normalize(step_text)
    if action == "click":
        for prefix, target in DIRECT_CLICK_TARGETS.items():
            if normalized.startswith(prefix):
                return target
        match = CLICK_TARGET_PATTERN.search(step_text)
        return _clean_target(match.group(1)) if match else None

    if action == "fill":
        match = FILL_TARGET_PATTERN.search(step_text)
        if not match:
            return None
        candidate = re.split(r"\b\d{6,}\b", match.group(1), maxsplit=1)[0]
        return _clean_target(candidate)

    if action == "select":
        if "opcion" in normalized:
            return None
        verb_match = re.match(
            r"(?:seleccionar|elegir|escoger)\s+(.+)",
            step_text,
            flags=re.IGNORECASE,
        )
        return _clean_target(verb_match.group(1)) if verb_match else None

    if action == "assert" and " o " not in normalized:
        match = SCREEN_TARGET_PATTERN.search(step_text)
        if match:
            return _clean_target(match.group(1))
        quoted = QUOTE_PATTERN.findall(step_text)
        if len(quoted) == 1 and any(
            word in normalized for word in ("mensaje", "texto", "titulo")
        ):
            return _clean_target(quoted[0])
    return None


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

    is_module_navigation = MODULE_PATTERN.search(step_text) and any(
        keyword in lower for keyword in NAVIGATE_KEYWORDS
    )
    if is_module_navigation:
        return ("navigate", None)

    if lower.startswith(("capturar", "tomar captura", "guardar evidencia")):
        return ("capture", None)

    is_manual_instruction = (
        lower.startswith(("nota:", "opcional:", "si es necesario"))
        or "segun el caso" in lower
        or "segun corresponda" in lower
        or "sftp" in lower
    )
    if is_manual_instruction:
        return ("manual", None)

    for kw in FILL_KEYWORDS:
        if kw in lower:
            return ("fill", _extract_value(step_text))

    if lower.startswith(("seleccionar", "elegir", "escoger")):
        if "clic" in lower or "click" in lower:
            return ("click", _extract_value(step_text))
        return ("select", _extract_select_value(step_text))

    for kw in SELECT_KEYWORDS:
        if kw in lower:
            return ("select", _extract_select_value(step_text))

    if lower.startswith(("confirmar la accion", "confirmar la solicitud")):
        return ("click", None)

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
        if re.search(rf"\b{re.escape(name)}\b", lower):
            return ("click", None)

    return ("manual", None)


def _map_element_name(step_text: str) -> str | None:
    lower = _normalize(step_text)
    for name, sel in ELEMENT_MAP.items():
        if re.search(rf"\b{re.escape(name)}\b", lower):
            return sel
    return None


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
        action, auto_value = _detect_action(step_text)
        selector = _map_element_name(step_text)
        target = _extract_semantic_target(step_text, action, selector)
        frame = f"iframe_{module_code.upper()}" if module_code else None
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
            target=target,
            value=value,
            frame_name=frame,
            retry_on_blur=retry,
            wait_after_ms=0,
            description=step_text[:120],
        ))

    return parsed


def parse_to_dict(description: str, module_code: str = "") -> list[dict]:
    return [
        {
            "action": s.action,
            "selector": s.selector,
            "target": s.target,
            "value": s.value,
            "frame_name": s.frame_name,
            "retry_on_blur": s.retry_on_blur,
            "wait_after_ms": s.wait_after_ms,
            "description": s.description,
        }
        for s in parse_description(description, module_code)
    ]
