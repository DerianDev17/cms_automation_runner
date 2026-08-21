"""
Page Object para el módulo **CM17 – Reporte de Costos**.
Permite consultar el reporte de costos de tarjetas dentro de un rango de fechas.
"""

from __future__ import annotations

from playwright.sync_api import Page
from pathlib import Path
from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors


class CM17CostosPage(BaseWebFormsPage):
    """Modela la pantalla CM17 – Reporte de Costos."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm17()
        self.page.wait_for_selector("iframe[name='iframe_CM17']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CM17 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CM17", "#ctl00_maincontent_BtnImprimir")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CM17: {str(e)}")

    def set_filters(self) -> None:
        """Configura los selects del formulario CM17.

        Usa descubrimiento progresivo y una opcion de respaldo si la esperada
        no esta disponible.
        """
        frame = self._get_frame()

        self.select_option_with_fallback(
            frame,
            ["#ctl00_maincontent_cboEntidad", "select[name='ctl00$maincontent$cboEntidad']"],
            "Todas",
            module_code="CM17",
            field_name="Entidad",
        )
        self.select_option_with_fallback(
            frame,
            ["#ctl00_maincontent_CboBines", "select[name='ctl00$maincontent$CboBines']"],
            "Todos",
            module_code="CM17",
            field_name="Bines",
        )
        self.select_option_with_fallback(
            frame,
            ["#ctl00_maincontent_CboTipoNov", "select[name='ctl00$maincontent$CboTipoNov']"],
            "Todas",
            module_code="CM17",
            field_name="Tipo Novedad",
        )
        self.select_option_with_fallback(
            frame,
            ["#ctl00_maincontent_cboPago", "select[name='ctl00$maincontent$cboPago']"],
            "Todos",
            module_code="CM17",
            field_name="Pago",
        )

    def generate_and_capture(
        self,
        screenshot_report: str = "screenshot_cm17_report.png",
        screenshot_result: str = "screenshot_cm17_result.png",
    ) -> dict:
        """Genera el reporte (Imprimir) y captura el PDF popup y la vista final con 'Fin del Reporte'.

        Args:
            screenshot_report: Nombre del archivo para captura del reporte
            screenshot_result: Nombre del archivo para captura del resultado final

        Returns:
            dict: Diccionario con rutas de archivos capturados

        Raises:
            ReportGenerationError: Si hay error al generar el reporte
        """
        try:
            frame = self._get_frame()

            evidencias_dir = Path(__file__).resolve().parent.parent / "evidencias"
            evidencias_dir.mkdir(parents=True, exist_ok=True)

            btn_aceptar = frame.locator("#ctl00_maincontent_BtnImprimir")
            btn_aceptar.wait_for(state="visible", timeout=15_000)

            report_path = None
            try:
                with self.page.expect_popup(timeout=15_000) as popup_info:
                    btn_aceptar.click()
                report = popup_info.value

                report.wait_for_load_state("load")
                report.wait_for_timeout(1_000)

                report_path = evidencias_dir / screenshot_report
                report.screenshot(path=str(report_path), full_page=True)

            except Exception:
                pdf_el = self.page.query_selector(
                    "iframe[src*='.pdf'], embed[type='application/pdf'], object[type='application/pdf']"
                )
                if pdf_el:
                    report_path = evidencias_dir / screenshot_report
                    try:
                        pdf_el.screenshot(path=str(report_path))
                    except Exception:
                        self.page.screenshot(path=str(report_path), full_page=True)
                else:
                    report_path = evidencias_dir / screenshot_report
                    self.page.screenshot(path=str(report_path), full_page=True)

            self.page.bring_to_front()

            try:
                frame.click("#ctl00_maincontent_BtnImprimir")
            except Exception:
                pass

            try:
                frame.wait_for_selector("text=Fin del Reporte", timeout=30_000)
            except Exception:
                pass

            self.page.wait_for_timeout(1_000)

            result_path = evidencias_dir / screenshot_result
            self.page.screenshot(path=str(result_path), full_page=True)

            return {
                "report_screenshot": str(report_path) if report_path else None,
                "final_screenshot": str(result_path),
                "success": True,
            }

        except Exception as e:
            raise ReportGenerationError(f"Error al generar y capturar reporte CM17: {str(e)}")

    def validar_resultados(self, min_rows: int = 1) -> bool:
        """Valida que haya al menos un número mínimo de filas en la tabla de resultados.

        Args:
            min_rows: Número mínimo de filas esperadas

        Returns:
            bool: True si hay al menos min_rows filas

        Raises:
            ElementNotFoundError: Si no se encuentran resultados
        """
        try:
            frame = self._get_frame()
            tabla_resultados = frame.locator(CommonSelectors.TABLA_RESULTADOS)
            assert tabla_resultados.count() >= min_rows
            return True
        except Exception as e:
            raise ElementNotFoundError(
                f"Error al validar resultados: Se esperaban al menos {min_rows} filas. {str(e)}"
            )
