"""
Page Object para el módulo **CM22 – Reporte de Tarjetas por Procesos**. Este
reporte agrupa las tarjetas por el proceso que las generó (emisión,
renovación, reposición, etc.)【547172095933312†L221-L224】.
"""

from playwright.sync_api import Page

from cms_automation.pages.base_webforms_page import BaseWebFormsPage
from cms_automation.utils.test_data import DataUnavailable, require_select_option
from utils.exceptions import ReportGenerationError
from utils.selectors import get_iframe_selector


class CM22ProcesosPage(BaseWebFormsPage):
    """Modela la pantalla CM22 – Reporte de Tarjetas por Procesos."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm22()
        self.page.wait_for_selector(get_iframe_selector("CM22"), timeout=30_000)

    def _get_frame(self):
        """Obtiene el frame de CM22 y espera que el botón Aceptar (BtnImprimir) esté visible."""
        iframe_el = self.page.wait_for_selector(get_iframe_selector("CM22"), timeout=30_000)
        frame = iframe_el.content_frame()
        if frame is None:
            raise RuntimeError("No se pudo obtener el frame de CM22")
        frame.wait_for_selector("#ctl00_maincontent_BtnImprimir", timeout=30_000)
        return frame

    def seleccionar_proceso(self, proceso: str | None = None) -> None:
        """Selecciona el proceso dentro del iframe sobre el cual generar el reporte.

        Usa descubrimiento progresivo: si el proceso indicado no existe entre las
        opciones del combo, lanza `DataUnavailable` en lugar de fallar con error
        genérico.
        """
        if not proceso:
            return

        frame = self._get_frame()
        proceso_selector = "#ctl00_maincontent_CboProceso"
        try:
            require_select_option(
                frame, proceso_selector, proceso,
                module_name="CM22", field_name="Proceso"
            )
            frame.select_option(proceso_selector, label=proceso)
        except DataUnavailable:
            raise

    def seleccionar_detallado(self) -> None:
        """Marca la opción 'Detallado' dentro del iframe si existe."""
        frame = self._get_frame()
        try:
            frame.get_by_label("Detallado").click()
        except Exception:
            try:
                frame.click("#ctl00_maincontent_OptOriD")
            except Exception:
                pass

    @staticmethod
    def _is_empty_result(body_text: str) -> bool:
        return "no existen movimientos registrados" in (body_text or "").casefold()

    def imprimir_y_capturar_report(self) -> dict[str, object]:
        """Captura el reporte o reconoce el estado valido sin movimientos."""
        frame = self._get_frame()

        btn = frame.locator("#ctl00_maincontent_BtnImprimir")
        btn.wait_for(state="visible", timeout=30_000)
        report_path = self.click_and_capture_popup(
            btn,
            "CM22",
            "reporte",
            timeout=5_000,
            optional=True,
        )
        result_path = self.capture_evidence("CM22", "resultado")
        body_text = frame.locator("body").inner_text()
        empty = self._is_empty_result(body_text)
        if report_path is None and not empty:
            raise ReportGenerationError(
                "CM22 no abrio el reporte ni mostro un estado vacio reconocido"
            )
        return {
            "success": True,
            "empty": empty,
            "report_screenshot": report_path,
            "result_screenshot": result_path,
        }

    def validar_resultados(self, min_rows: int = 1) -> None:
        """Valida que la tabla de resultados dentro del frame tenga al menos `min_rows` filas."""
        frame = self._get_frame()
        if self._is_empty_result(frame.locator("body").inner_text()):
            return
        rows = frame.locator("table tr")
        count = rows.count()
        assert count >= min_rows, f"Se esperaban al menos {min_rows} filas, pero se encontraron {count}"

    def set_date_range_days(self, days: int = 15) -> None:
        """No se encontraron campos de fecha en CM22. Método mantenido por compatibilidad."""
        pass

    def run_and_capture(self, proceso: str | None = None, days: int = 15) -> dict[str, object]:
        """Conveniencia: seleccionar proceso (opcional), marcar detallado e imprimir/capturar."""
        self.seleccionar_proceso(proceso)
        self.seleccionar_detallado()
        return self.imprimir_y_capturar_report()
