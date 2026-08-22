"""
Helpers para cargar y validar datos de prueba por modulo.
Tambien soporta datos runtime via variables de entorno (TEST_CARDS, TEST_ACCOUNTS, TEST_CLIENTS).
"""

from __future__ import annotations

import atexit
import csv
import os
import tempfile
from enum import Enum
from pathlib import Path
from typing import Iterable
from uuid import uuid4


class CaseStatus(str, Enum):
    SUCCESS = "success"
    DATA_INVALID = "data_invalid"
    APP_ERROR = "app_error"
    AUTOMATION_ERROR = "automation_error"


class DataUnavailable(Exception):
    """Indica que el caso no tiene datos ejecutables en el entorno actual."""


DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "tests" / "data"
_RUNTIME_CSV_FILES: set[Path] = set()


def cleanup_runtime_csv_files() -> None:
    """Elimina datos runtime temporales creados por este proceso."""
    while _RUNTIME_CSV_FILES:
        _RUNTIME_CSV_FILES.pop().unlink(missing_ok=True)


atexit.register(cleanup_runtime_csv_files)


def _normalize_module_name(module_name: str) -> str:
    module = (module_name or "").strip().lower()
    if not module:
        raise DataUnavailable("Nombre de modulo vacio para cargar fixtures")
    return module


def load_cases(
    module_name: str,
    *,
    data_dir: str | Path = DEFAULT_DATA_DIR,
    required_columns: Iterable[str] = (),
) -> list[dict[str, str]]:
    """Carga casos desde `tests/data/<modulo>.csv` y valida columnas minimas."""
    module = _normalize_module_name(module_name)
    path = Path(data_dir) / f"{module}.csv"
    if not path.exists():
        raise DataUnavailable(f"No existe fixture de datos para {module_name}: {path}")

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise DataUnavailable(f"Fixture de {module_name} no tiene encabezados")

        missing = set(required_columns) - set(reader.fieldnames)
        if missing:
            raise DataUnavailable(
                f"Fixture de {module_name} no tiene columnas requeridas: {sorted(missing)}"
            )

        cases = [
            validate_case(module_name, {k: (v or "").strip() for k, v in row.items()}, required_columns)
            for row in reader
            if any((value or "").strip() for value in row.values())
        ]

    if not cases:
        raise DataUnavailable(f"Fixture de {module_name} no contiene casos ejecutables")
    return cases


def validate_case(
    module_name: str,
    case: dict[str, str],
    required_columns: Iterable[str] = (),
) -> dict[str, str]:
    """Valida que un caso tenga datos minimos y estado esperado conocido."""
    missing_values = [column for column in required_columns if not case.get(column)]
    if missing_values:
        raise DataUnavailable(
            f"Caso de {module_name} no tiene valores para columnas requeridas: {missing_values}"
        )

    status = (case.get("expected_status") or CaseStatus.SUCCESS.value).strip()
    valid_statuses = {item.value for item in CaseStatus}
    if status not in valid_statuses:
        raise DataUnavailable(
            f"Caso de {module_name} tiene expected_status invalido: {status}"
        )
    case["expected_status"] = status
    return case


def discover_select_options(frame, select_selector: str) -> list[str]:
    options = frame.locator(f"{select_selector} option").all_text_contents()
    return [opt.strip() for opt in options]


def require_select_option(
    frame,
    select_selector: str,
    label: str,
    *,
    module_name: str = "",
    field_name: str = "",
    allow_empty: bool = False,
) -> list[str]:
    """Valida que `label` exista entre las opciones del <select>. Si no,
    lanza `DataUnavailable` con las opciones disponibles.

    Retorna la lista de opciones descubiertas para que el caller pueda
    usarla adicionalmente si lo desea.
    """
    options = discover_select_options(frame, select_selector)
    if not options and not allow_empty:
        raise DataUnavailable(
            f"{field_name or 'Combo'} sin opciones en {module_name}. "
            f"Selector: {select_selector}"
        )
    if label not in options:
        preview = ", ".join(options[:10])
        suffix = f" (+{len(options) - 10} más)" if len(options) > 10 else ""
        raise DataUnavailable(
            f"{field_name or 'Opción'} '{label}' no disponible en {module_name}. "
            f"Opciones ({len(options)}): {preview}{suffix}"
        )
    return options


def mark_data_unavailable(reason: str) -> None:
    """Marca el caso como no ejecutable usando pytest.skip."""
    import pytest

    pytest.skip(f"Datos de prueba no disponibles: {reason}")


# --- Datos runtime via variables de entorno ---

def _create_runtime_csv(env_var: str, headers: list[str], transform_row) -> str | None:
    """Si la variable de entorno `env_var` esta definida, crea un CSV temporal y retorna su path."""
    raw = os.getenv(env_var, "").strip()
    if not raw:
        return None
    items = [item.strip() for item in raw.split(",") if item.strip()]
    if not items:
        return None
    csv_path = (
        Path(tempfile.gettempdir())
        / f"cms_{env_var.lower()}_{os.getpid()}_{uuid4().hex}.csv"
    )
    try:
        with csv_path.open("x", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(headers)
            for item in items:
                writer.writerow(transform_row(item))
    except Exception:
        csv_path.unlink(missing_ok=True)
        raise
    _RUNTIME_CSV_FILES.add(csv_path)
    return str(csv_path)


def get_runtime_cards_csv() -> str | None:
    """Retorna el path al CSV temporal de tarjetas, o None si TEST_CARDS no esta definido."""
    return _create_runtime_csv("TEST_CARDS", ["card_number"], lambda item: [item])


def get_runtime_accounts_csv() -> str | None:
    """Retorna el path al CSV temporal de cuentas, o None si TEST_ACCOUNTS no esta definido.
    Formato de TEST_ACCOUNTS: 'cuenta:tipo,cuenta:tipo' (ej: '0101:AH,0202:CC')
    Si no se especifica tipo, se usa 'AH' por defecto.
    """
    def transform(item: str) -> list[str]:
        if ":" in item:
            cuenta, tipo = item.split(":", 1)
            return [cuenta.strip(), tipo.strip()]
        return [item, "AH"]

    return _create_runtime_csv("TEST_ACCOUNTS", ["cuenta", "tipo"], transform)


def get_runtime_clients() -> list[str]:
    """Retorna la lista de identificaciones desde TEST_CLIENTS, o lista vacia."""
    raw = os.getenv("TEST_CLIENTS", "").strip()
    if not raw:
        return []
    return [c.strip() for c in raw.split(",") if c.strip()]


def resolve_csv_path(default_path: Path, runtime_func) -> str:
    """Resuelve la ruta del CSV: runtime > archivo existente > excepcion."""
    runtime_path = runtime_func()
    if runtime_path:
        return runtime_path
    if default_path.exists():
        return str(default_path)
    raise FileNotFoundError(f"CSV de datos no encontrado: {default_path}. "
                            f"Define la variable de entorno correspondiente o crea el archivo.")
