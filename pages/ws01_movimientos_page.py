"""
Page Object para el módulo **WS01 – Reporte de Movimientos Switch**.
Permite generar reportes de movimientos del switch con opción de visualizar
el detalle completo de las transacciones.
"""

from playwright.sync_api import Page, TimeoutError as PWTimeout
from datetime import datetime, timedelta

from cms_automation.utils.evidence import capture_screenshot, timestamped_filename
from cms_automation.utils.test_data import DataUnavailable


class WS01MovimientosPage:
    """Modela la pantalla WS01 – Reporte de Movimientos Switch."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def open_from_menu(self, menu_page) -> None:
        """Utiliza el MenuPage para abrir este módulo."""
        menu_page.open_ws01()
        # Esperar al iframe del módulo en lugar del texto que puede estar oculto
        self.page.wait_for_selector("iframe[name='iframe_WS01']", timeout=30_000)

    def _get_frame(self):
        """Retorna el frame interno del módulo WS01 (o lanza si no existe)."""
        iframe_el = self.page.wait_for_selector("iframe[name='iframe_WS01']", timeout=30_000)
        frame = iframe_el.content_frame()
        if frame is None:
            raise RuntimeError("No se pudo obtener el frame de WS01")
        return frame

    def set_fechas(self, fecha_fin: datetime = None) -> None:
        """Configura el rango de fechas para el reporte.
        
        Args:
            fecha_fin: Fecha fin del reporte (por defecto hoy).
                     La fecha inicio se calcula automáticamente como 15 días antes.
        """
        if fecha_fin is None:
            fecha_fin = datetime.now()
        fecha_inicio = fecha_fin - timedelta(days=15)
        
        frame = self._get_frame()
        
        # Formatear fechas en el formato esperado por el datepicker (yyyy/MM/dd)
        fecha_inicio_str = fecha_inicio.strftime("%Y/%m/%d")
        fecha_fin_str = fecha_fin.strftime("%Y/%m/%d")
        
        # Llenar los campos de fecha
        frame.fill("#ctl00_maincontent_TxtFechaDesde", fecha_inicio_str)
        frame.fill("#ctl00_maincontent_TxtFechaHasta", fecha_fin_str)

    def seleccionar_detalle(self) -> None:
        """Selecciona la opción 'Detalles' en el frame y valida que quedó marcada."""
        frame = self._get_frame()
        # Hacer click en radio button 'Detalles'
        frame.locator("xpath=//*[@id='ctl00_maincontent_RBOK0_1']").click()
        # Validar que quedó seleccionado
        assert frame.locator("xpath=//*[@id='ctl00_maincontent_RBOK0_1']").is_checked(), \
            "No quedó seleccionado 'Detalles'"

    @staticmethod
    def _first_meaningful_option(options: list[str]) -> int:
        for index, option in enumerate(options):
            normalized = " ".join((option or "").casefold().split())
            if normalized and "seleccione" not in normalized:
                return index
        raise DataUnavailable("WS01 no tiene redes de origen disponibles")

    def seleccionar_red_origen_disponible(self) -> str:
        """Selecciona el primer origen real descubierto en el formulario."""
        frame = self._get_frame()
        selector = (
            "xpath=//td[contains(normalize-space(.), 'Red Origen')]"
            "/following-sibling::td//select"
        )
        control = frame.locator(selector).first
        options = control.locator("option").all_text_contents()
        index = self._first_meaningful_option(options)
        control.select_option(index=index)
        return options[index].strip()

    def generar_y_capturar_reporte(self) -> dict[str, object]:
        """Genera el reporte y captura el popup PDF en evidencias/."""
        frame = self._get_frame()
        boton_generar = frame.locator("xpath=//*[@id='ctl00_maincontent_BtnGenerar']")
        boton_generar.wait_for(state="visible", timeout=15_000)

        try:
            with self.page.expect_popup(timeout=5_000) as popup_info:
                boton_generar.click()
            report_page = popup_info.value
            try:
                report_page.wait_for_load_state("load")
                report_page.locator("body").wait_for(state="visible", timeout=15_000)
                report_path = capture_screenshot(
                    report_page,
                    timestamped_filename("ws01_report"),
                )
            finally:
                report_page.close()
            empty = False
        except PWTimeout:
            body_text = frame.locator("body").inner_text()
            normalized = " ".join(body_text.casefold().split())
            if "debe seleccionar una red de origen" in normalized:
                raise DataUnavailable("WS01 requiere una red de origen disponible")
            empty = "no existen" in normalized or "sin resultados" in normalized
            report_path = None

        self.page.bring_to_front()
        result_path = capture_screenshot(
            self.page,
            timestamped_filename("ws01_result"),
        )
        return {
            "success": True,
            "empty": empty,
            "report_screenshot": report_path,
            "result_screenshot": result_path,
        }
