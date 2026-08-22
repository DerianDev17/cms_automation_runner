"""
Page Object para el módulo **CMC2 – Reposición Tarjetas Anuladas**.
Permite buscar una tarjeta anulada por su número y ejecutar la
reposición de la misma.
"""

from __future__ import annotations

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError
from utils.test_data import DataUnavailable


class CMC2ReposicionAnuladasPage(BaseWebFormsPage):
    """Modela la pantalla CMC2 – Reposición Tarjetas Anuladas."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        """Abre el módulo CMC2 desde el menú principal y espera el iframe."""
        menu_page.open_cmc2()
        self.page.wait_for_selector("iframe[name='iframe_CMC2']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CMC2 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CMC2", "#ctl00_maincontent_BtnReponer")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CMC2: {str(e)}")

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
            raise ElementNotFoundError(f"Error al buscar tarjeta {numero_tarjeta} en CMC2: {str(e)}")

    def reponer(self) -> None:
        """Presiona el botón Reponer para ejecutar la reposición de la tarjeta anulada.

        Raises:
            ElementNotFoundError: Si no se encuentra el botón de reponer.
        """
        try:
            frame = self._get_frame()
            btn_reponer = frame.locator("#ctl00_maincontent_BtnReponer")
            btn_reponer.wait_for(state="visible", timeout=15_000)
            btn_reponer.click()
            frame.wait_for_timeout(1_500)
        except Exception as e:
            raise ElementNotFoundError(f"Error al reponer tarjeta en CMC2: {str(e)}")

    def capture_evidencia(self, label: str) -> str:
        return self.capture_evidence("CMC2", label)


    def run_single(self, numero_tarjeta: str | None = None) -> dict:
        """Ejecuta el flujo completo de reposición de tarjeta anulada.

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
            evidencia_consulta = self.capture_evidencia(f"consulta_{numero_tarjeta}")

            self.reponer()
            evidencia_final = self.capture_evidencia(f"reposicion_{numero_tarjeta}")

            return {
                "success": True,
                "card_number": numero_tarjeta,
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
