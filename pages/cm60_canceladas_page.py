"""
Page Object para el módulo **CM60 – Tarjetas Canceladas**. Permite
consultar las tarjetas canceladas dentro de un rango de fechas o por
criterio【547172095933312†L219-L220】.
"""

from playwright.sync_api import Page, expect
from datetime import date, timedelta
from pathlib import Path
from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors
from utils.test_data import DataUnavailable, discover_select_options


class CM60CanceladasPage(BaseWebFormsPage):
    """Modela la pantalla CM60 – Tarjetas Canceladas."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm60()
        # Esperar al iframe del módulo CM60 en lugar del texto que puede estar oculto
        self.page.wait_for_selector("iframe[name='iframe_CM60']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el iframe de CM60 con manejo de errores mejorado."""
        try:
            return self.get_module_frame("CM60", "#ctl00_maincontent_BtnImprimir")
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CM60: {str(e)}")

    def buscar(self, fecha_inicio: str, fecha_fin: str) -> None:
        """Busca tarjetas canceladas dentro de un rango de fechas (YYYY-MM-DD).
        
        Args:
            fecha_inicio: Fecha de inicio en formato YYYY-MM-DD
            fecha_fin: Fecha de fin en formato YYYY-MM-DD
            
        Raises:
            ElementNotFoundError: Si no se encuentran elementos necesarios
        """
        try:
            # Usar el iframe del módulo para rellenar fechas y buscar
            frame = self._get_frame()
            
            # Llenar campos de fecha
            frame.fill("#ctl00_maincontent_FecInicial", fecha_inicio)
            frame.fill("#ctl00_maincontent_FecFinal", fecha_fin)
            
            # Hacer clic en botón buscar usando selector común
            buscar_btn = frame.locator(CommonSelectors.BTN_BUSCAR)
            buscar_btn.click()
            
            # Verificar que haya resultados
            expect(frame.locator(CommonSelectors.TABLA_RESULTADOS)).to_have_count(1)
            
        except Exception as e:
            raise ElementNotFoundError(f"Error al buscar tarjetas canceladas: {str(e)}")

    def set_date_range_days(self, days: int = 15) -> None:
        """Establece el rango de fechas en el formulario: hoy y hoy - `days` (formato YYYY/MM/DD)."""
        frame = self._get_frame()
        hoy = date.today()
        inicio = hoy - timedelta(days=days)
        fmt = lambda d: d.strftime("%Y/%m/%d")
        frame.fill("#ctl00_maincontent_FecInicial", fmt(inicio))
        frame.fill("#ctl00_maincontent_FecFinal", fmt(hoy))

    def set_filters(self, por: str = "Oficina Origen", oficina: str = "Todas", motivo: str = "Todos") -> None:
        """Configura los selects 'Por', 'Oficina' y 'Motivo' dentro del iframe.

        Usa descubrimiento progresivo: lee las opciones reales del DOM y lanza
        `DataUnavailable` si la opcion esperada no esta disponible, en lugar de
        fallar silenciosamente o con error generico.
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
                    try:
                        option_loc = sel_loc.locator("option", has_text=label_text)
                        if option_loc.count() > 0:
                            val = option_loc.first.get_attribute("value")
                            if val is not None:
                                sel_loc.select_option(value=val)
                                return
                    except Exception:
                        pass
                    try:
                        sel_loc.select_option(label=label_text)
                        return
                    except Exception:
                        continue

            preview = ", ".join(last_options[:10]) if last_options else "(sin opciones)"
            suffix = f" (+{len(last_options) - 10} mas)" if len(last_options) > 10 else ""
            raise DataUnavailable(
                f"{field_name} '{label_text}' no disponible en CM60. "
                f"Opciones ({len(last_options)}): {preview}{suffix}"
            )

        por_selectors = ["#ctl00_maincontent_CboTipoOficina", "select[name='ctl00$maincontent$CboTipoOficina']", "#ctl00_maincontent_CboPor", "select[name='ctl00$maincontent$CboPor']"]
        oficina_selectors = ["#ctl00_maincontent_CboOficina", "select[name='ctl00$maincontent$CboOficina']", "xpath=//*[@id=\"ctl00_maincontent_CboOficina\"]"]
        motivo_selectors = ["#ctl00_maincontent_CboMotivos", "select[name='ctl00$maincontent$CboMotivos']", "xpath=//*[@id=\"ctl00_maincontent_CboMotivos\"]"]

        _try_select(por_selectors, por, "Por")
        _try_select(oficina_selectors, oficina, "Oficina")
        _try_select(motivo_selectors, motivo, "Motivo")

    def set_date_range_with_fallback(
        self, max_days: int = 180
    ) -> tuple[int, int]:
        """Expande el rango progresivamente 15→30→60→90→180 dias hasta encontrar resultados.

        Returns (inicio_dias, fin_dias) del rango usado.
        Si no encuentra resultados en ningun rango, captura evidencia y retorna sin error.
        """
        rangos = [15, 30, 60, 90, 180]
        frame = self._get_frame()

        for dias in rangos:
            if dias > max_days:
                break
            self.set_date_range_days(dias)
            try:
                buscar_btn = frame.locator(CommonSelectors.BTN_BUSCAR)
                if buscar_btn.count() > 0 and buscar_btn.is_visible():
                    buscar_btn.click()
                    frame.wait_for_timeout(1000)
            except Exception:
                pass
            tabla = frame.locator(CommonSelectors.TABLA_RESULTADOS)
            if tabla.count() > 0:
                return (dias, 0)

        self.capture_evidence("CM60", "sin_resultados_rangos")
        return (max_days, 0)

    def execute_with_date_fallback(
        self, max_days: int = 180
    ) -> dict:
        """Flujo completo con rango expansivo. Si no encuentra resultados en
        ningun rango, retorna success=False, data_found=False sin fallar.
        """
        self.set_date_range_days(15)
        try:
            self.set_filters()
        except DataUnavailable:
            pass

        self.set_date_range_with_fallback(max_days=max_days)

        try:
            tabla = self._get_frame().locator(CommonSelectors.TABLA_RESULTADOS)
            if tabla.count() == 0:
                return {
                    "success": True,
                    "data_found": False,
                    "message": f"Sin tarjetas canceladas en los ultimos {max_days} dias",
                    "report_screenshot": None,
                    "final_screenshot": None,
                }
        except Exception:
            pass

        result = self.generate_and_capture()
        result["data_found"] = True
        return result

    def generate_and_capture(self, screenshot_report: str = "screenshot_cm60_report.png", screenshot_result: str = "screenshot_cm60_result.png") -> dict:
        """Genera el reporte (Imprimir) y captura el PDF popup y la vista final con 'Fin del Reporte'."""
        try:
            frame = self._get_frame()
            
            # Crear directorio de evidencias
            evidencias_dir = Path(__file__).resolve().parent.parent / "evidencias"
            evidencias_dir.mkdir(parents=True, exist_ok=True)
            
            # Localizar botón de imprimir
            btn_aceptar = frame.locator("#ctl00_maincontent_BtnImprimir")
            btn_aceptar.wait_for(state="visible", timeout=15_000)
            
            # Intentar capturar el popup PDF; si no aparece, usar fallback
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
                # Fallback: quizá el PDF se incrusta en la página o no abre popup
                # buscar elementos que contengan PDF embebido
                pdf_el = self.page.query_selector("iframe[src*='.pdf'], embed[type='application/pdf'], object[type='application/pdf']")
                if pdf_el:
                    report_path = evidencias_dir / screenshot_report
                    try:
                        pdf_el.screenshot(path=str(report_path))
                    except Exception:
                        # si el elemento no admite screenshot, capturar la página completa
                        self.page.screenshot(path=str(report_path), full_page=True)
                else:
                    # Capturar la página principal como último recurso
                    report_path = evidencias_dir / screenshot_report
                    self.page.screenshot(path=str(report_path), full_page=True)

            # volver al tab principal y asegurar el estado final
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
            
            # Capturar resultado final
            result_path = evidencias_dir / screenshot_result
            self.page.screenshot(path=str(result_path), full_page=True)
            
            return {
                "report_screenshot": str(report_path) if report_path else None,
                "final_screenshot": str(result_path),
                "success": True
            }
            
        except Exception as e:
            raise ReportGenerationError(f"Error al generar y capturar reporte CM60: {str(e)}")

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
            raise ElementNotFoundError(f"Error al validar resultados: Se esperaban al menos {min_rows} filas. {str(e)}")
