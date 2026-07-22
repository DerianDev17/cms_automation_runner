"""Stubs de Page Objects para los ciclos de vida de tarjetas."""

from playwright.sync_api import Page
from pages.cm01_page import CM01Page 
import itertools
# --- Tarjetas nominadas ----------------------------------------------------

def cm01_solicitud_tarjeta_nominada(page: Page) -> None:
    """
    CM01 – Solicitud por Nombre:
    - Abre CM01
    - Consulta con varios (apellido, nombre)
    - Itera filas: doble-clic, Edit->(primer checkbox habilitado)->Update->(primer checkbox habilitado)->Continuar
    - Si aparece 'Ya tiene tarjeta principal', intenta siguiente fila / siguiente combinación
    - Éxito: aparecen selectores de la pestaña 'Generales'
    """
    page.wait_for_selector("input[placeholder='Opción']", timeout=15_000)

    cm01 = CM01Page(page)
    cm01.open()
    cm01.select_buscar_por("Consulta Por Nombre")

    apellidos = ["PEDROZA", "RODRIGUEZ", "PEREZ", "LOPEZ", "SANCHEZ", "PEDRO"]
    nombres   = ["PEDRO", "JUAN", "ANA", "CARLOS", "MARIA"]

    for ape, nom in itertools.product(apellidos, nombres):
        cm01.consultar_por_nombre(ape, nom)
        if cm01.seleccionar_y_continuar_hasta_generales():
            return

    raise AssertionError(
        "CM01: No se pudo llegar a 'Generales'. "
        "Se agotaron filas y combinaciones (mensaje 'ya tiene tarjeta principal' o errores)."
    )
def cm10_emision_tarjetas_nominada(page: Page) -> None:
    """Ejecuta CM10 – Emisión de tarjetas para el ciclo nominada."""

    raise NotImplementedError("Pendiente: CM10 Emisión de tarjetas nominada")


def cm07_recepcion_tarjetas_nominada(page: Page) -> None:
    """Ejecuta CM07 – Recepción de tarjetas para el ciclo nominada."""

    raise NotImplementedError("Pendiente: CM07 Recepción de tarjetas nominada")


def cm03_entrega_tarjetas_nominada(page: Page) -> None:
    """Ejecuta CM03 – Entrega de tarjetas para el ciclo nominada."""

    raise NotImplementedError("Pendiente: CM03 Entrega de tarjetas nominada")


def cm02_tarjeta_adicional_nominada(page: Page) -> None:
    """Ejecuta CM02 – Solicitud de tarjeta adicional para el ciclo nominada."""

    raise NotImplementedError("Pendiente: CM02 Tarjeta adicional nominada")


# --- Tarjetas innominadas --------------------------------------------------


def cm83_cupos_por_oficina_innominada(page: Page) -> None:
    """Ejecuta CM83 – Cupos por oficina para el ciclo innominada."""

    raise NotImplementedError("Pendiente: CM83 Cupos por oficina innominada")


def cm70_solicitud_tarjetas_innominadas(page: Page) -> None:
    """Ejecuta CM70 – Solicitud de tarjetas innominadas."""

    raise NotImplementedError("Pendiente: CM70 Solicitud de tarjetas innominadas")


def cm10_emision_tarjetas_innominada(page: Page) -> None:
    """Ejecuta CM10 – Emisión de tarjetas para el ciclo innominada."""

    raise NotImplementedError("Pendiente: CM10 Emisión de tarjetas innominada")


def cm07_recepcion_tarjetas_innominada(page: Page) -> None:
    """Ejecuta CM07 – Recepción de tarjetas para el ciclo innominada."""

    raise NotImplementedError("Pendiente: CM07 Recepción de tarjetas innominada")


def cm06_mantenimiento_tarjetas_innominada(page: Page) -> None:
    """Ejecuta CM06 – Mantenimiento de tarjetas para el ciclo innominada."""

    raise NotImplementedError("Pendiente: CM06 Mantenimiento de tarjetas innominada")
