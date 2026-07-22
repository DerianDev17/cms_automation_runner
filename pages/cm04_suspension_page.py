"""
Page Object para el módulo **CM04 – Suspensión / Reposición de Tarjetas**.
Permite buscar una tarjeta por su número, seleccionar el motivo de
suspensión o reposición y ejecutar la acción correspondiente.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors
from utils.test_data import DataUnavailable, get_runtime_cards_csv


class CM04SuspensionPage(BaseWebFormsPage):
    """Modela la pantalla CM04 – Suspensión / Reposición de Tarjetas."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        """Abre el módulo CM04 desde el menú principal y espera el iframe."""
        menu_page.open_cm04()
        self.page.wait_for_selector("iframe[name='iframe_CM04']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CM04 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CM04", "#ctl00_maincontent_BtnAceptar")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CM04: {str(e)}")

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
            raise ElementNotFoundError(f"Error al buscar tarjeta {numero_tarjeta} en CM04: {str(e)}")

    def seleccionar_motivo(self, motivo: str) -> None:
        """Selecciona el motivo de suspensión o reposición del combo.

        Args:
            motivo: Texto visible de la opción a seleccionar en el combo de motivo.

        Raises:
            ElementNotFoundError: Si no se encuentra el combo de motivo.
            DataUnavailable: Si la opción no está disponible en el combo.
        """
        try:
            frame = self._get_frame()
            combo_motivo = frame.locator("#ctl00_maincontent_CboMotivo")
            combo_motivo.wait_for(state="visible", timeout=10_000)

            opciones = [o.strip() for o in combo_motivo.locator("option").all_text_contents()]
            if motivo not in opciones:
                preview = ", ".join(opciones[:10])
                suffix = f" (+{len(opciones) - 10} más)" if len(opciones) > 10 else ""
                raise DataUnavailable(
                    f"Motivo '{motivo}' no disponible en CM04. "
                    f"Opciones ({len(opciones)}): {preview}{suffix}"
                )

            combo_motivo.select_option(label=motivo)
            frame.wait_for_timeout(500)
        except DataUnavailable:
            raise
        except Exception as e:
            raise ElementNotFoundError(f"Error al seleccionar motivo '{motivo}' en CM04: {str(e)}")

    def ejecutar_accion(self) -> str | None:
        """Presiona el botón Aceptar para ejecutar la suspensión o reposición.

        Raises:
            ElementNotFoundError: Si no se encuentra el botón de aceptar.
        """
        try:
            frame = self._get_frame()
            btn_aceptar = frame.locator("#ctl00_maincontent_BtnAceptar")
            btn_aceptar.wait_for(state="visible", timeout=15_000)
            report_path = self.click_and_capture_popup(
                btn_aceptar,
                "CM04",
                "acuse_cancelacion",
                timeout=20_000,
            )
            frame.wait_for_timeout(1_500)
            return report_path
        except Exception as e:
            raise ElementNotFoundError(f"Error al ejecutar acción en CM04: {str(e)}")

    def mensaje_resultado(self) -> str:
        frame = self._get_frame()
        try:
            frame.locator("text=Suspendida CORRECTAMENTE").first.wait_for(timeout=30_000)
        except Exception:
            pass
        try:
            return frame.locator("body").inner_text(timeout=10_000)
        except Exception:
            return ""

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
        path = evidencias_dir / f"cm04_{label}_{timestamp}.png"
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

    def run_single(
        self, numero_tarjeta: str | None = None, motivo: str = "Suspensión"
    ) -> dict:
        """Ejecuta el flujo completo de suspensión/reposición para una tarjeta.

        Args:
            numero_tarjeta: Número de tarjeta a procesar. Si es None,
                se carga desde los datos runtime.
            motivo: Motivo de la suspensión o reposición.

        Returns:
            dict: Información sobre el resultado de la ejecución.
        """
        try:
            if not numero_tarjeta:
                numero_tarjeta = self.load_card_from_runtime()

            self.buscar_tarjeta(numero_tarjeta)
            evidencia_busqueda = self.capture_evidencia(f"consulta_{numero_tarjeta}")

            self.seleccionar_motivo(motivo)
            evidencia_motivo = self.capture_evidencia(f"motivo_{motivo}")

            report_path = self.ejecutar_accion()
            message = self.mensaje_resultado()
            evidencia_final = self.capture_evidencia(f"accion_{numero_tarjeta}")
            success = "SUSPENDIDA CORRECTAMENTE" in message.upper() or bool(report_path)

            return {
                "success": success,
                "card_number": numero_tarjeta,
                "motivo": motivo,
                "message": message,
                "evidencia_busqueda": evidencia_busqueda,
                "evidencia_motivo": evidencia_motivo,
                "evidencia_final": evidencia_final,
                "report_screenshot": report_path,
            }
        except DataUnavailable:
            raise
        except Exception as e:
            return {
                "success": False,
                "card_number": numero_tarjeta or "desconocida",
                "error": str(e),
            }
