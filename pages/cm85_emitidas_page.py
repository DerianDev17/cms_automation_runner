"""
Page Object para el módulo **CM85 – Reporte de Tarjetas Emitidas**. Este
reporte lista las tarjetas emitidas en un periodo de tiempo y permite
exportar la información【547172095933312†L211-L213】.
"""

from playwright.sync_api import Page, expect
from pathlib import Path
from utils.test_data import DataUnavailable, discover_select_options, require_select_option
from utils.exceptions import ElementNotFoundError, ReportGenerationError
from utils.selectors import CommonSelectors, get_iframe_selector


class CM85EmitidasPage:
    """Modela la pantalla CM85 – Reporte de Tarjetas Emitidas."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm85()
        # esperar al iframe del módulo CM85
        self.page.wait_for_selector("iframe[name='iframe_CM85']", timeout=30_000)

    def _get_frame(self):
        """Obtiene el frame del módulo CM85 con manejo de errores mejorado."""
        try:
            iframe_selector = get_iframe_selector("CM85")
            iframe_el = self.page.wait_for_selector(iframe_selector, timeout=30_000)
            frame = iframe_el.content_frame()
            if frame is None:
                raise ElementNotFoundError("No se pudo obtener el frame de CM85")
            return frame
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener frame de CM85: {str(e)}")

    def set_bin(self, bin_label: str) -> None:
        frame = self._get_frame()
        selector = "#ctl00_maincontent_CboBines"
        frame.wait_for_selector(selector, timeout=10_000)
        require_select_option(frame, selector, bin_label, module_name="CM85", field_name="BIN")
        frame.locator(selector).select_option(label=bin_label)

    def uncheck_modelo_oficina(self) -> None:
        frame = self._get_frame()
        try:
            chk_modelo = frame.locator("#ctl00_maincontent_ChkTodosModelo")
            if chk_modelo.count() > 0:
                chk_modelo.uncheck()
        except Exception:
            pass
        try:
            chk_ofi = frame.locator("#ctl00_maincontent_ChkTodasOfi")
            if chk_ofi.count() > 0:
                chk_ofi.uncheck()
        except Exception:
            pass

    def set_modelo(self, modelo_label: str) -> str:
        """Selecciona el modelo indicado. Si no esta disponible, usa el primer
        modelo de la lista y retorna el label realmente seleccionado."""
        frame = self._get_frame()
        selector = "#ctl00_maincontent_CboModelo"
        frame.wait_for_selector(selector, timeout=10_000)

        try:
            require_select_option(frame, selector, modelo_label, module_name="CM85", field_name="Modelo")
            frame.locator(selector).select_option(label=modelo_label)
            return modelo_label
        except DataUnavailable:
            options = discover_select_options(frame, selector)
            if options:
                fallback = options[0]
                print(f"[CM85] Modelo '{modelo_label}' no disponible. Usando '{fallback}'.")
                sel = frame.locator(selector)
                sel.wait_for(state="visible", timeout=10_000)
                try:
                    sel.select_option(label=fallback)
                except Exception:
                    sel.select_option(index=0)
                return fallback
            raise

    def set_fecha_emision(self, fecha_str: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_GMFechaEmision", fecha_str)

    def procesar_and_capture(self, screenshot_report: str = "screenshot_cm85_report.png") -> str:
        """
        Procesa el reporte y captura la evidencia.
        
        Returns:
            str: Ruta del archivo de evidencia capturado
            
        Raises:
            ReportGenerationError: Si hay un error al procesar o capturar
        """
        try:
            frame = self._get_frame()
            btn_procesar = frame.locator("#ctl00_maincontent_BtnProcesar")
            btn_procesar.wait_for(state="visible", timeout=15_000)
            
            with self.page.expect_popup() as popup_info:
                btn_procesar.click()
                
            report = popup_info.value
            report.wait_for_load_state("load")
            report.wait_for_timeout(1_000)
            
            # Crear directorio de evidencias
            evid_path = Path(__file__).resolve().parent.parent / "evidencias"
            evid_path.mkdir(parents=True, exist_ok=True)
            
            # Capturar screenshot
            rpt_path = evid_path / screenshot_report
            report.screenshot(path=str(rpt_path), full_page=True)
            report.close()
            
            return str(rpt_path)
            
        except Exception as e:
            raise ReportGenerationError(f"Error al procesar y capturar reporte CM85: {str(e)}")

    def buscar(self, fecha_inicio: str, fecha_fin: str) -> None:
        """
        Filtra las tarjetas emitidas entre las fechas indicadas.
        
        Args:
            fecha_inicio: Fecha de inicio en formato esperado por el datepicker
            fecha_fin: Fecha de fin en formato esperado por el datepicker
            
        Raises:
            ElementNotFoundError: Si no se encuentran los campos de fecha
        """
        try:
            frame = self._get_frame()
            
            # Actualizar selectores para datepicker con múltiples opciones
            fecha_inicio_selectors = [
                "#ctl00_maincontent_TxtFechaInicio",
                "input[name='fechaInicio']",
                "input[placeholder*='inicio']",
                "input[placeholder*='desde']"
            ]
            
            fecha_fin_selectors = [
                "#ctl00_maincontent_TxtFechaFin",
                "input[name='fechaFin']",
                "input[placeholder*='fin']",
                "input[placeholder*='hasta']"
            ]
            
            # Encontrar y llenar campo de fecha inicio
            fecha_inicio_field = None
            for selector in fecha_inicio_selectors:
                try:
                    element = frame.locator(selector)
                    if element.count() > 0:
                        fecha_inicio_field = element.first
                        break
                except Exception:
                    continue
                    
            if fecha_inicio_field is None:
                raise ElementNotFoundError("No se encontró el campo de fecha de inicio")
                
            fecha_inicio_field.fill(fecha_inicio)
            
            # Encontrar y llenar campo de fecha fin
            fecha_fin_field = None
            for selector in fecha_fin_selectors:
                try:
                    element = frame.locator(selector)
                    if element.count() > 0:
                        fecha_fin_field = element.first
                        break
                except Exception:
                    continue
                    
            if fecha_fin_field is None:
                raise ElementNotFoundError("No se encontró el campo de fecha de fin")
                
            fecha_fin_field.fill(fecha_fin)
            
            # Hacer clic en buscar usando selectores comunes
            frame.click(CommonSelectors.BTN_BUSCAR)
            
            # Verificar que hay resultados
            expect(frame.locator(CommonSelectors.TABLA_RESULTADOS)).to_have_count(1)
            
        except Exception as e:
            raise ElementNotFoundError(f"Error al buscar tarjetas emitidas: {str(e)}")

    def exportar_excel(self) -> str:
        """
        Exporta el reporte generado a Excel y valida la descarga.
        
        Returns:
            str: Ruta del archivo descargado
            
        Raises:
            ReportGenerationError: Si hay un error al exportar o validar el archivo
        """
        try:
            frame = self._get_frame()
            
            # Iniciar la descarga
            with self.page.expect_download() as download_info:
                frame.click(CommonSelectors.BTN_EXPORTAR)
                
            download = download_info.value
            
            # Esperar a que la descarga se complete
            download_path = download.path()
            
            if download_path is None:
                raise ReportGenerationError("La descarga falló o el archivo no existe")
                
            # Mover el archivo a la carpeta de evidencias con nombre apropiado
            evid_path = Path(__file__).resolve().parent.parent / "evidencias"
            evid_path.mkdir(parents=True, exist_ok=True)
            
            timestamp = __import__('datetime').datetime.now().strftime("%H%M%S")
            filename = f"cm85_reporte_{timestamp}.xlsx"
            final_path = evid_path / filename
            
            # Copiar el archivo descargado a la ubicación final
            import shutil
            shutil.copy(str(download_path), str(final_path))
            
            return str(final_path)
            
        except Exception as e:
            raise ReportGenerationError(f"Error al exportar a Excel: {str(e)}")
