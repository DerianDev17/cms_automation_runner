from playwright.sync_api import Page
from datetime import date, datetime, timedelta
from pathlib import Path
import re
from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors


class WS02TransaccionesPage(BaseWebFormsPage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_ws02()
        self.page.wait_for_selector("iframe[name='iframe_WS02']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de WS02 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("WS02", "#ctl00_maincontent_BtnConsultar")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de WS02: {str(e)}")

    # ---------- helpers de fecha ----------
    def _detect_strftime_pattern(self, frame, selector: str) -> str:
        """Detecta formato de fecha por placeholder/value del input."""
        el = frame.locator(selector)
        ph = (el.get_attribute("placeholder") or "").strip()
        val = (el.input_value() or "").strip()

        sample = ph or val
        # dd/MM/yyyy
        if re.search(r"\b\d{2}/\d{2}/\d{4}\b", sample):
            return "%d/%m/%Y"
        # yyyy/MM/dd
        if re.search(r"\b\d{4}/\d{2}/\d{2}\b", sample):
            return "%Y/%m/%d"
        # fallback seguro (la mayoría de CMS locales usan dd/MM/yyyy)
        return "%d/%m/%Y"

    def _fmt(self, d: date | datetime, pattern: str) -> str:
        if isinstance(d, datetime):
            d = d.date()
        return d.strftime(pattern)

    def _fill_and_blur(self, frame, selector: str, value: str) -> None:
        el = frame.locator(selector)
        el.click()
        # limpiar por si queda valor anterior
        el.press("Control+A")
        el.press("Delete")
        el.type(value, delay=20)  # tipeo “humano” suele disparar onChange
        el.press("Tab")

    # ---------- API pública ----------
    def set_rango_ultimos_dias(self, dias: int = 7) -> None:
        """Establece rango: desde = hoy - dias, hasta = hoy."""
        frame = self._get_frame()
        sel_desde = "#ctl00_maincontent_TxtFechaDesde"
        sel_hasta = "#ctl00_maincontent_TxtFechaHasta"

        pattern = self._detect_strftime_pattern(frame, sel_desde)
        hoy = date.today()
        desde = hoy - timedelta(days=dias)

        desde_s = self._fmt(desde, pattern)
        hasta_s = self._fmt(hoy, pattern)

        self._fill_and_blur(frame, sel_desde, desde_s)
        self._fill_and_blur(frame, sel_hasta, hasta_s)

    def consultar_y_capturar(self, screenshot_results: str = "screenshot_ws02_results.png") -> dict:
        """Consulta transacciones y captura los resultados.
        
        Args:
            screenshot_results: Nombre del archivo para captura de resultados
            
        Returns:
            dict: Diccionario con información de la captura
            
        Raises:
            ElementNotFoundError: Si no se encuentran elementos necesarios
            ReportGenerationError: Si hay error al generar la captura
        """
        try:
            frame = self._get_frame()

            # Intentar el boton por ID; si falla, probar alternativas
            btn_selectors = [
                "#ctl00_maincontent_BtnConsultar",
                "input[value='Consultar']",
                "button:has-text('Consultar')",
            ]
            consultar_btn = None
            for sel in btn_selectors:
                loc = frame.locator(sel)
                if loc.count() > 0:
                    consultar_btn = loc.first
                    break
            if consultar_btn is None:
                raise ElementNotFoundError(
                    f"No se encontró botón de consulta (probados: {btn_selectors})"
                )
            consultar_btn.wait_for(state="visible", timeout=15_000)
            consultar_btn.click()

            timeout_ms = 30_000
            result_type = "none"
            detail_count = 0

            # 1) esperar tabla con filas (indicador mas generico)
            try:
                frame.locator("table tr").first.wait_for(state="visible", timeout=timeout_ms)
                rows = frame.locator("table tr").count()
                if rows > 0:
                    result_type = "table_rows"
            except Exception:
                pass

            # 2) si no hay tabla, esperar "Detalle" o mensajes de sin resultados
            if result_type == "none":
                result_patterns = {
                    "detalle": ["text=Detalle"],
                    "no_results": [
                        CommonSelectors.MSG_NO_REGISTROS,
                        "text=Sin resultados",
                        "text=No se encontraron",
                        "text=No existen registros",
                    ],
                }
                for rtype, selectors in result_patterns.items():
                    for sel in selectors:
                        try:
                            loc = frame.locator(sel).first
                            loc.wait_for(state="visible", timeout=timeout_ms)
                            result_type = rtype
                            if rtype == "detalle":
                                detail_count = frame.locator("text=Detalle").count()
                            break
                        except Exception:
                            continue
                    if result_type != "none":
                        break

            if result_type == "none":
                self.page.wait_for_timeout(2000)
                rows_after = frame.locator("table tr").count()
                if rows_after > 0:
                    result_type = "table_rows"

            if result_type == "none":
                raise ElementNotFoundError(
                    "La consulta no mostró resultados visibles (tabla, 'Detalle' ni mensaje de 'sin registros')."
                )

            # Evidencia
            self.page.wait_for_timeout(1000)
            evidencias_dir = Path(__file__).resolve().parent.parent / "evidencias"
            evidencias_dir.mkdir(parents=True, exist_ok=True)
            
            screenshot_path = evidencias_dir / screenshot_results
            self.page.screenshot(path=str(screenshot_path), full_page=True)
            
            return {
                "screenshot_path": str(screenshot_path),
                "detail_count": detail_count,
                "result_type": result_type,
                "success": True,
            }
            
        except Exception as e:
            if isinstance(e, (ElementNotFoundError, ReportGenerationError)):
                raise
            raise ReportGenerationError(f"Error al consultar y capturar transacciones WS02: {str(e)}")
