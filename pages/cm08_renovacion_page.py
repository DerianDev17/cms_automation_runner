"""
Page Object para el módulo **CM08 – Renovación por Vigencia**.
Permite consultar una tarjeta por su número, visualizar su fecha
de vencimiento y ejecutar la renovación de la misma.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors
from utils.test_data import DataUnavailable, get_runtime_cards_csv


class CM08RenovacionPage(BaseWebFormsPage):
    """Modela la pantalla CM08 – Renovación por Vigencia."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        """Abre el módulo CM08 desde el menú principal y espera el iframe."""
        menu_page.open_cm08()
        self.page.wait_for_selector("iframe[name='iframe_CM08']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CM08 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CM08", "#ctl00_maincontent_BtnRenovar")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CM08: {str(e)}")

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
            raise ElementNotFoundError(f"Error al buscar tarjeta {numero_tarjeta} en CM08: {str(e)}")

    def obtener_fecha_vencimiento(self) -> str:
        """Lee la fecha de vencimiento actual de la tarjeta desde el formulario.

        Returns:
            str: Fecha de vencimiento mostrada en el campo correspondiente.

        Raises:
            ElementNotFoundError: Si no se puede leer la fecha de vencimiento.
        """
        try:
            frame = self._get_frame()
            loc = frame.locator("#ctl00_maincontent_FecVencimiento")
            if loc.count() > 0:
                return loc.first.input_value().strip()
            return ""
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener fecha de vencimiento en CM08: {str(e)}")

    def renovar(self) -> None:
        """Presiona el botón Renovar para ejecutar la renovación de la tarjeta.

        Raises:
            ElementNotFoundError: Si no se encuentra el botón de renovar.
        """
        try:
            frame = self._get_frame()
            btn_renovar = frame.locator("#ctl00_maincontent_BtnRenovar")
            btn_renovar.wait_for(state="visible", timeout=15_000)
            btn_renovar.click()
            frame.wait_for_timeout(1_500)
        except Exception as e:
            raise ElementNotFoundError(f"Error al renovar tarjeta en CM08: {str(e)}")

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
        path = evidencias_dir / f"cm08_{label}_{timestamp}.png"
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
        """Ejecuta el flujo completo de renovación para una tarjeta.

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
            fecha_vencimiento = self.obtener_fecha_vencimiento()
            evidencia_consulta = self.capture_evidencia(f"consulta_{numero_tarjeta}")

            self.renovar()
            evidencia_final = self.capture_evidencia(f"renovacion_{numero_tarjeta}")

            return {
                "success": True,
                "card_number": numero_tarjeta,
                "fecha_vencimiento": fecha_vencimiento,
                "evidencia_consulta": evidencia_consulta,
                "evidencia_final": evidencia_final,
            }
        except DataUnavailable:
            raise
        except Exception as e:
            return {
                "success": False,
                "card_number": numero_tarjeta or "desconocida",
                "error": str(e),
            }
