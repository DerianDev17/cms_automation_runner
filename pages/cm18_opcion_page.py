"""
Page Object para el modulo **CM18 - Tarjetas por Opcion**. Este reporte
clasifica las tarjetas segun una opcion o criterio seleccionado por el
usuario.
"""

from playwright.sync_api import Page, expect

from cms_automation.utils.evidence import capture_screenshot, timestamped_filename


class CM18OpcionPage:
    """Modela la pantalla CM18 – Tarjetas por Opción."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.frame = None

    def open_from_menu(self, menu_page) -> None:
        self._menu_page = menu_page
        menu_page.open_cm18()
        # Esperar a que el iframe del módulo CM18 esté visible y guardar el frame
        expect(self.page.locator("iframe[name='iframe_CM18']")).to_be_visible()
        iframe_el = self.page.wait_for_selector("iframe[name='iframe_CM18']", timeout=30_000)
        self.frame = iframe_el.content_frame()
        if self.frame is None:
            raise RuntimeError("No se pudo obtener el frame de CM18")

    def seleccionar_opcion(self, opcion: str, fecha_inicio: str = "2025/09/02", fecha_fin: str = "2025/09/22") -> None:
        """Selecciona la opción deseada y rellena fechas dentro del iframe.

        Actualmente la UI espera las fechas y la selección del modo "Detallado"
        para generar el reporte. El parámetro `opcion` se deja por compatibilidad
        con los tests, pero la implementación aplica los pasos conocidos.
        """
        if self.frame is None:
            self.open_from_menu(self._menu_page)

        # Rellenar fechas (selectores específicos del CM18)
        self.frame.fill("#ctl00_maincontent_GTMFechaInicio", fecha_inicio)
        self.frame.fill("#ctl00_maincontent_GTMFechaFin", fecha_fin)

        # Seleccionar el modo 'Detallado' (selector conocido en la UI)
        try:
            self.frame.click("#ctl00_maincontent_OptOriD")
        except Exception:
            # Si no existe el radio, ignoramos y seguimos (la UI puede variar)
            pass
        # pequeña espera para que la UI procese los cambios
        self.frame.wait_for_timeout(500)

    def generar_reporte(self, screenshot_report_path: str = "screenshot_cm18_report.png", screenshot_result_path: str = "screenshot_cm18_main.png") -> dict:
        """Hace click en imprimir/generar, captura el popup PDF y toma una captura del panel."""
        if self.frame is None:
            raise RuntimeError("El frame de CM18 no esta inicializado. Llame a open_from_menu primero.")

        btn_imprimir = self.frame.locator("#ctl00_maincontent_BtnImprimir:not([disabled])")
        btn_imprimir.wait_for(state="visible", timeout=30_000)

        with self.page.expect_popup() as popup_info:
            btn_imprimir.click()
        report = popup_info.value
        report.wait_for_load_state("load")
        report.wait_for_timeout(1_000)
        report_path = None
        try:
            report_path = capture_screenshot(report, timestamped_filename("cm18_report"))
        except Exception:
            pass
        report.close()

        self.page.bring_to_front()
        self.page.wait_for_timeout(1_000)
        final_path = None
        try:
            final_path = capture_screenshot(self.page, timestamped_filename("cm18_main"))
        except Exception:
            pass
        return {
            "success": bool(report_path),
            "report_screenshot": report_path,
            "final_screenshot": final_path,
        }

    def validar_resultados(self, min_rows: int = 1) -> None:
        """Valida que la tabla de resultados dentro del frame tenga al menos `min_rows` filas."""
        if self.frame is None:
            raise RuntimeError("El frame de CM18 no está inicializado. Llame a open_from_menu primero.")

        rows = self.frame.locator("table tr")
        # Esperar un poco a que la tabla se renderice
        self.frame.wait_for_timeout(500)
        count = rows.count()
        assert count >= min_rows, f"Se esperaban al menos {min_rows} filas, pero se encontraron {count}"
