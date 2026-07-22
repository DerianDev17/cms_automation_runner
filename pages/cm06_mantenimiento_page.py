"""
Page Object para el módulo **CM06 – Mantenimiento de Tarjetas**.
Permite consultar una tarjeta por su número, visualizar sus datos
y guardar modificaciones si se requieren.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors
from utils.test_data import DataUnavailable, get_runtime_cards_csv


class CM06MantenimientoPage(BaseWebFormsPage):
    """Modela la pantalla CM06 – Mantenimiento de Tarjetas."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        """Abre el módulo CM06 desde el menú principal y espera el iframe."""
        menu_page.open_cm06()
        self.page.wait_for_selector("iframe[name='iframe_CM06']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CM06 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CM06", "#ctl00_maincontent_BtnAceptar")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CM06: {str(e)}")

    def buscar_tarjeta(self, numero_tarjeta: str) -> None:
        """Busca una tarjeta por su número dentro del iframe del módulo.

        Args:
            numero_tarjeta: Número de tarjeta a consultar.

        Raises:
            ElementNotFoundError: Si falla la búsqueda de la tarjeta.
        """
        try:
            frame = self._get_frame()
            frame.fill("#ctl00_maincontent_TxtNumeroTarjeta", numero_tarjeta)
            buscar_btn = frame.locator("#ctl00_maincontent_BtnConsultar")
            buscar_btn.wait_for(state="visible", timeout=15_000)
            buscar_btn.click()
            frame.wait_for_timeout(2_000)
        except Exception as e:
            raise ElementNotFoundError(f"Error al buscar tarjeta {numero_tarjeta} en CM06: {str(e)}")

    def obtener_datos_tarjeta(self) -> dict[str, str]:
        """Lee los datos actuales de la tarjeta desde el formulario.

        Devuelve un diccionario con los valores visibles de los campos
        del formulario de mantenimiento.

        Returns:
            dict: Diccionario con los datos visibles de la tarjeta.

        Raises:
            ElementNotFoundError: Si no se pueden leer los datos del formulario.
        """
        try:
            frame = self._get_frame()
            datos = {}

            campos = {
                "numero_tarjeta": "#ctl00_maincontent_TxtNumeroTarjeta",
                "nombre": "#ctl00_maincontent_TxtNombre",
                "estado": "#ctl00_maincontent_TxtEstado",
                "limite": "#ctl00_maincontent_TxtLimite",
                "fecha_vencimiento": "#ctl00_maincontent_TxtFechaVencimiento",
            }

            for clave, selector in campos.items():
                try:
                    loc = frame.locator(selector)
                    if loc.count() > 0:
                        datos[clave] = loc.first.input_value().strip()
                except Exception:
                    datos[clave] = ""

            return datos
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener datos de la tarjeta en CM06: {str(e)}")

    def guardar_cambios(self) -> None:
        """Presiona el botón Aceptar para guardar los cambios en la tarjeta.

        Raises:
            ElementNotFoundError: Si no se encuentra el botón de guardar.
        """
        try:
            frame = self._get_frame()
            btn_aceptar = frame.locator("#ctl00_maincontent_BtnAceptar")
            btn_aceptar.wait_for(state="visible", timeout=15_000)
            btn_aceptar.click()
            frame.wait_for_timeout(1_500)
        except Exception as e:
            raise ElementNotFoundError(f"Error al guardar cambios en CM06: {str(e)}")

    def capture_evidencia(self, label: str) -> str:
        """Captura un screenshot de evidencia y retorna la ruta del archivo.

        Args:
            label: Etiqueta descriptiva para el nombre del archivo.

        Returns:
            str: Ruta absoluta del archivo de evidencia generado.
        """
        evidencias_dir = Path(__file__).resolve().parent.parent / "evidencias"
        evidencias_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = evidencias_dir / f"cm06_{label}_{timestamp}.png"
        self.page.screenshot(path=str(path), full_page=True)
        return str(path)

    def load_card_from_runtime(self) -> str:
        """Carga el número de tarjeta desde los datos runtime (TEST_CARDS).

        Returns:
            str: Número de la primera tarjeta disponible.

        Raises:
            DataUnavailable: Si no hay tarjetas configuradas en runtime.
        """
        runtime_csv = get_runtime_cards_csv()
        if not runtime_csv:
            raise DataUnavailable("No se encontraron tarjetas de prueba (TEST_CARDS no definido)")

        import csv
        with open(runtime_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                card = (row.get("card_number") or "").strip()
                if card:
                    return card

        raise DataUnavailable("El CSV runtime de tarjetas no contiene datos válidos")

    def run_single(self, numero_tarjeta: str | None = None) -> dict:
        """Ejecuta el flujo completo de mantenimiento para una tarjeta.

        Args:
            numero_tarjeta: Número de tarjeta a procesar. Si es None,
                se carga desde los datos runtime.

        Returns:
            dict: Información sobre el resultado de la ejecución.
        """
        try:
            if not numero_tarjeta:
                numero_tarjeta = self.load_card_from_runtime()

            self.buscar_tarjeta(numero_tarjeta)
            datos = self.obtener_datos_tarjeta()

            evidencia_busqueda = self.capture_evidencia(f"consulta_{numero_tarjeta}")

            return {
                "success": True,
                "card_number": numero_tarjeta,
                "datos": datos,
                "evidencia_busqueda": evidencia_busqueda,
            }
        except DataUnavailable:
            raise
        except Exception as e:
            return {
                "success": False,
                "card_number": numero_tarjeta or "desconocida",
                "error": str(e),
            }
