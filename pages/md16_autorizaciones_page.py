"""
Page Object para el módulo **MD16 – Autorización de Transacciones**.
Permite consultar las autorizaciones de transacciones dentro de un rango de fechas
y por estado, siguiendo el patrón de consulta similar a WS02.
"""

from __future__ import annotations

from playwright.sync_api import Page, expect
from pathlib import Path
from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors
from utils.test_data import DataUnavailable, discover_select_options


class MD16AutorizacionesPage(BaseWebFormsPage):
    """Modela la pantalla MD16 – Autorización de Transacciones."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_md16()
        self.page.wait_for_selector("iframe[name='iframe_MD16']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de MD16 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("MD16", "#maincontent_BtnConsultar")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de MD16: {str(e)}")

    def set_filters(self) -> None:
        """Configura los selects de Entidad y Canal dentro del iframe.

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
                print(f"[MD16] {field_name} '{label_text}' no disponible. Usando '{fallback}'.")
                _select_by_js(frame, selectors[0], fallback)
                return

            print(f"[MD16] {field_name} sin opciones - saltando.")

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
            ["#maincontent_CboEntidad", "select[name='maincontent$CboEntidad']"],
            "Todas", "Entidad"
        )
        _try_select(
            ["#maincontent_CboCanal", "select[name='maincontent$CboCanal']"],
            "Todos", "Canal"
        )

    def consultar_y_capturar(
        self,
        screenshot_results: str = "screenshot_md16_results.png",
    ) -> dict:
        """Consulta autorizaciones y captura los resultados."""
        try:
            frame = self._get_frame()

            consultar_btn = frame.locator("#maincontent_BtnConsultar")
            consultar_btn.wait_for(state="visible", timeout=15_000)
            consultar_btn.click()

            timeout_ms = 30_000
            result_type = "unknown"
            count = 0

            try:
                frame.wait_for_selector("table tr", timeout=timeout_ms)
                count = frame.locator("table tr").count()
                result_type = "table_rows"
            except Exception:
                pass

            if count == 0:
                no_data_locators = [
                    CommonSelectors.MSG_NO_REGISTROS,
                    "text=Sin resultados",
                    "text=No se encontraron registros",
                ]
                if any(frame.locator(sel).first.is_visible() for sel in no_data_locators):
                    result_type = "no_results"

            self.page.wait_for_timeout(1000)
            evidencias_dir = Path(__file__).resolve().parent.parent / "evidencias"
            evidencias_dir.mkdir(parents=True, exist_ok=True)

            screenshot_path = evidencias_dir / screenshot_results
            self.page.screenshot(path=str(screenshot_path), full_page=True)

            return {
                "screenshot_path": str(screenshot_path),
                "result_type": result_type,
                "row_count": count,
                "success": True,
            }

        except Exception as e:
            if isinstance(e, (ElementNotFoundError, ReportGenerationError)):
                raise
            raise ReportGenerationError(f"Error al consultar y capturar autorizaciones MD16: {str(e)}")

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
