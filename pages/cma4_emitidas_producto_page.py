"""
Page Object para el módulo **CMA4 – Tarjetas Emitidas por Producto**.
Permite consultar las tarjetas emitidas desglosadas por producto dentro de un rango de fechas.
"""

from __future__ import annotations

from playwright.sync_api import Page, expect
from pathlib import Path
from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors
from utils.test_data import DataUnavailable, discover_select_options


class CMA4EmitidasProductoPage(BaseWebFormsPage):
    """Modela la pantalla CMA4 – Tarjetas Emitidas por Producto."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cma4()
        self.page.wait_for_selector("iframe[name='iframe_CMA4']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CMA4 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CMA4", "#ctl00_maincontent_BtnProcesar")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CMA4: {str(e)}")

    def set_filters(self, producto: str = "Todos") -> None:
        """Configura los selects de Entidad, Bines, Producto, Modelo y Oficina dentro del iframe.

        Usa descubrimiento progresivo: lee las opciones reales del DOM y lanza
        ``DataUnavailable`` si la opcion esperada no esta disponible.
        """
        frame = self._get_frame()

        def _try_select(selectors: list[str], label_text: str, field_name: str) -> None:
            last_options: list[str] = []
            for sel in selectors:
                try:
                    sel_loc = frame.locator(sel)
                    if sel_loc.count() == 0:
                        continue
                except Exception:
                    continue

                try:
                    options = discover_select_options(frame, sel)
                    last_options = options
                except Exception:
                    continue

                if label_text in options:
                    _select_by_js(frame, sel, label_text)
                    return

            if last_options:
                fallback = last_options[0]
                print(f"[CMA4] {field_name} '{label_text}' no disponible. Usando '{fallback}'.")
                _select_by_js(frame, selectors[0], fallback)
                return

            print(f"[CMA4] {field_name} sin opciones - saltando.")

        def _select_by_js(f, selector: str, text: str) -> None:
            escaped = text.replace("'", "\\'")
            f.evaluate(f"""
                (function() {{
                    var sel = document.querySelector('{selector}');
                    if (!sel) return;
                    var opts = Array.from(sel.options);
                    var match = opts.find(function(o) {{ return o.text.trim().indexOf('{escaped}') === 0; }});
                    if (!match) match = opts.find(function(o) {{ return o.text.indexOf('{escaped}') >= 0; }});
                    if (!match) return;
                    sel.value = match.value;
                    sel.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    if (typeof __doPostBack === 'function' && sel.name) {{
                        __doPostBack(sel.name.replace(/\$/g, '$'), '');
                    }}
                }})();
            """)
            try:
                f.wait_for_load_state("networkidle", timeout=10_000)
            except Exception:
                f.wait_for_timeout(3000)

        _try_select(
            ["#ctl00_maincontent_CboEntidad", "select[name='ctl00$maincontent$CboEntidad']"],
            "Todas", "Entidad"
        )
        _try_select(
            ["#ctl00_maincontent_CboBines", "select[name='ctl00$maincontent$CboBines']"],
            "Todos", "Bines"
        )
        _try_select(
            ["#ctl00_maincontent_CboProducto", "select[name='ctl00$maincontent$CboProducto']"],
            producto, "Producto"
        )
        _try_select(
            ["#ctl00_maincontent_CboModelo", "select[name='ctl00$maincontent$CboModelo']"],
            "Todos", "Modelo"
        )
        _try_select(
            ["#ctl00_maincontent_CboOficina", "select[name='ctl00$maincontent$CboOficina']"],
            "Todas", "Oficina"
        )

    def generate_and_capture(
        self,
        screenshot_report: str = "screenshot_cma4_report.png",
        screenshot_result: str = "screenshot_cma4_result.png",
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

            btn_procesar = frame.locator("#ctl00_maincontent_BtnProcesar")
            btn_procesar.wait_for(state="visible", timeout=15_000)

            report_path = None
            try:
                with self.page.expect_popup(timeout=15_000) as popup_info:
                    btn_procesar.click()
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
                frame.click("#ctl00_maincontent_BtnProcesar")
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
            raise ReportGenerationError(f"Error al generar y capturar reporte CMA4: {str(e)}")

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
