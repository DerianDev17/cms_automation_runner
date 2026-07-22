"""
Page Object para el módulo **CM16 – Tarjeta por Cuenta**. Permite
consultar las tarjetas asociadas a una cuenta bancaria específica【547172095933312†L214-L220】.
"""

from playwright.sync_api import Page, expect
from pathlib import Path
from ..utils.exceptions import DataLoadingError, ElementNotFoundError, InvalidDataError, ReportGenerationError
from ..utils.selectors import CommonSelectors, get_iframe_selector
from ..utils.test_data import DataUnavailable, require_select_option
from .base_account_page import BaseAccountPage


class CM16CuentaPage(BaseAccountPage):
    """Modela la pantalla CM16 – Tarjeta por Cuenta."""

    def __init__(self, page: Page) -> None:
        # Inicializar la clase base
        super().__init__()
        self.page = page
        # Configurar ruta por defecto para cuentas
        self.default_accounts_csv = Path(__file__).resolve().parent.parent / "tests" / "data" / "accounts_corrected.csv"

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm16()
        # esperar al iframe del módulo CM16
        self.page.wait_for_selector("iframe[name='iframe_CM16']", timeout=30_000)
        
    def _get_frame(self):
        """Obtiene el frame interno del módulo CM16 con manejo de errores mejorado."""
        try:
            iframe_el = self.page.wait_for_selector(get_iframe_selector("CM16"), timeout=30_000)
            frame = iframe_el.content_frame()
            if frame is None:
                raise ElementNotFoundError("No se pudo obtener el frame de CM16")
            return frame
        except Exception as e:
            raise ElementNotFoundError(f"Error al obtener el frame de CM16: {str(e)}")
         

    def buscar_por_cuenta_en_frame(self, cuenta: str, tipo_cuenta: str = "AH") -> None:
        """Realiza la búsqueda dentro del iframe: valida tipo cuenta mediante
        descubrimiento progresivo y rellena el número de cuenta."""
        try:
            frame = self._get_frame()
            tipo_selector = "select#ctl00_maincontent_CboTipoCuenta"
            frame.wait_for_selector(tipo_selector, timeout=10_000)
            require_select_option(
                frame, tipo_selector, tipo_cuenta,
                module_name="CM16", field_name="Tipo de cuenta"
            )
            frame.locator(tipo_selector).select_option(label=tipo_cuenta)
            frame.locator("input#ctl00_maincontent_TxtCuenta").fill(cuenta)
        except DataUnavailable:
            raise
        except Exception as e:
            raise ElementNotFoundError(f"Error al buscar cuenta {cuenta}: {str(e)}")

    def procesar_and_capture(self, cuenta: str, tipo_cuenta: str = "AH", screenshot_report: str = "screenshot_cm16_report.png") -> dict:
        """
        Ejecuta la búsqueda en el iframe, pulsa Aceptar y captura el popup PDF.
        
        Args:
            cuenta: Número de cuenta a procesar
            tipo_cuenta: Tipo de cuenta (AH por defecto)
            screenshot_report: Nombre del screenshot
            
        Returns:
            dict: Diccionario con información de la captura
            
        Raises:
            ReportGenerationError: Si hay error al generar el reporte
            ElementNotFoundError: Si no se encuentra algún elemento
        """
        try:
            frame = self._get_frame()
            # asegurar que selects/input estén rellenados
            self.buscar_por_cuenta_en_frame(cuenta, tipo_cuenta)

            # Click en Aceptar dentro del iframe y capturar popup
            with self.page.expect_popup() as popup_info:
                frame.get_by_role("button", name="Aceptar").click()
            report_page = popup_info.value
            report_page.wait_for_load_state("load")
            report_page.wait_for_timeout(1_000)
            
            # Capturar el reporte en el popup y la pantalla principal.
            captured_files = {}
            evidencias_dir = Path(__file__).resolve().parent.parent / "evidencias"
            evidencias_dir.mkdir(parents=True, exist_ok=True)
            from datetime import datetime
            timestamp = datetime.now().strftime('%H%M%S')
            
            try:
                screenshot_path = evidencias_dir / f"cm16_reporte_{cuenta}_{timestamp}.png"
                report_page.screenshot(path=str(screenshot_path), full_page=True)
                captured_files['report_screenshot'] = str(screenshot_path)
            except Exception as e:
                captured_files['report_error'] = f"Error capturando reporte: {str(e)}"
            
            # Cerrar el popup
            report_page.close()
            
            # Volver a la página principal y capturar pantalla final
            self.page.bring_to_front()
            self.page.wait_for_timeout(500)
            
            try:
                final_screenshot = evidencias_dir / f"cm16_final_{cuenta}_{timestamp}.png"
                self.page.screenshot(path=str(final_screenshot), full_page=True)
                captured_files['final_screenshot'] = str(final_screenshot)
            except Exception as e:
                captured_files['final_error'] = f"Error capturando pantalla final: {str(e)}"
            
            return captured_files
            
        except Exception as e:
            raise ReportGenerationError(f"Error al procesar y capturar cuenta {cuenta}: {str(e)}")

    def validar_resultados(self, min_rows: int = 1) -> bool:
        """
        Valida que la tabla de resultados contenga al menos `min_rows` filas.
        
        Args:
            min_rows: Número mínimo de filas esperadas
            
        Returns:
            bool: True si hay suficientes filas, False en caso contrario
            
        Raises:
            ElementNotFoundError: Si no se encuentra la tabla de resultados
        """
        try:
            rows = self.page.locator(CommonSelectors.TABLA_RESULTADOS)
            assert rows.count() >= min_rows
            return True
        except Exception as e:
            raise ElementNotFoundError(f"No se encontraron suficientes filas en la tabla de resultados: {str(e)}")
        
    def run_for_account(self, account_number: str, account_type: str = "AH") -> dict:
        """
        Ejecuta el flujo completo para una cuenta específica.
        
        Args:
            account_number: Número de cuenta a procesar
            account_type: Tipo de cuenta (AH por defecto)
            
        Returns:
            dict: Información sobre el resultado de la ejecución
        """
        try:
            captured = self.procesar_and_capture(cuenta=account_number, tipo_cuenta=account_type)
            return {"success": True, "account_number": account_number, "account_type": account_type, "captured_files": captured}
        except Exception as e:
            return {
                'success': False,
                'account_number': account_number,
                'account_type': account_type,
                'error': str(e)
            }
        
    def run_all_from_csv(self, csv_path: str = None) -> dict:
        """
        Carga cuentas desde CSV y ejecuta el flujo para cada una.
        
        Args:
            csv_path: Ruta al archivo CSV. Si es None, usa tests/data/accounts.csv
            
        Returns:
            dict: Resultados de la ejecución con información de éxito/fracaso
            
        Raises:
            FileNotFoundError: Si no se encuentra el archivo CSV
            ValueError: Si el CSV no contiene cuentas válidas
        """
        try:
            accounts = self.load_accounts_from_csv(csv_path)
        except (DataLoadingError, InvalidDataError) as exc:
            raise DataUnavailable(f"No se encontraron cuentas validas para CM16: {exc}") from exc
        if not accounts:
            raise DataUnavailable("No se encontraron cuentas validas en el CSV")
        
        results = {
            'total_accounts': len(accounts),
            'successful': [],
            'failed': [],
            'errors': []
        }
        
        for i, account in enumerate(accounts, 1):
            try:
                cuenta = account.get('cuenta')
                tipo = account.get('tipo', 'AH')
                
                if not cuenta or not cuenta.strip():
                    raise ValueError(f"Cuenta inválida en fila {i}")
                
                result = self.run_for_account(cuenta.strip(), tipo)
                
                if 'success' in result and result['success'] is False:
                    # Si el método retornó un error
                    error_info = {
                        'cuenta': cuenta.strip(),
                        'tipo': tipo,
                        'error': result.get('error', 'Error desconocido'),
                        'row': i
                    }
                    results['failed'].append(error_info)
                    results['errors'].append(error_info)
                else:
                    # Éxito
                    results['successful'].append({
                        'cuenta': cuenta.strip(),
                        'tipo': tipo,
                        'captured_files': result.get('captured_files', {})
                    })
                
            except Exception as e:
                error_info = {
                    'cuenta': account.get('cuenta', 'desconocida'),
                    'tipo': account.get('tipo', 'AH'),
                    'error': str(e),
                    'row': i
                }
                results['failed'].append(error_info)
                results['errors'].append(error_info)
        
        return results
