"""
Page Object para el módulo **CM14 – Trazabilidad de Tarjetas**.
Según la guía operativa, este módulo permite rastrear la historia de cada
tarjeta emitida, consultando eventos como emisión, renovación, reimpresión o
suspensión. La automatización de este módulo incluye la apertura desde el menú principal, la búsqueda de una tarjeta
mediante su número y la validación de que se presentan resultados en la
tabla.
"""

from playwright.sync_api import Page, expect
from pages.base_report_page import BaseReportPage
import csv
from pathlib import Path
from datetime import datetime


class CM14TrazabilidadPage(BaseReportPage):
    """Modela la pantalla CM14 – Trazabilidad de Tarjetas."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        """Utiliza el `MenuPage` para abrir este módulo."""
        menu_page.open_cm14()
        # Esperar a que el iframe de CM14 esté visible
        expect(self.page.locator("iframe[name='iframe_CM14']")).to_be_visible()

    def _get_frame(self):
        """Retorna el frame interno del módulo CM14 (o lanza si no existe)."""
        iframe_el = self.page.wait_for_selector("iframe[name='iframe_CM14']", timeout=30_000)
        frame = iframe_el.content_frame()
        if frame is None:
            raise RuntimeError("No se pudo obtener el frame de CM14")
        return frame

    def buscar_por_numero_en_frame(self, numero_tarjeta: str) -> None:
        """Busca la tarjeta dentro del iframe usando el campo y postback del CMS."""
        frame = self._get_frame()
        # selectores específicos del CM14 (actualizar si cambia la UI)
        frame.fill("#ctl00_maincontent_TxtTarjeta", numero_tarjeta)
        # disparar postback que la aplicación espera
        frame.evaluate("__doPostBack('ctl00$maincontent$TxtTarjeta','');")
        frame.wait_for_timeout(2_000)

    def imprimir_y_capturar_report(self, tarjeta: str) -> dict:
        """
        Presiona el botón 'Imprimir', espera el popup PDF, captura el reporte y vuelve.
        
        Args:
            tarjeta: Número de tarjeta para incluir en el nombre del archivo
            
        Returns:
            dict: Diccionario con las rutas de los archivos capturados
        """
        frame = self._get_frame()
        
        # Pulsar Imprimir y esperar a que se abra el popup con el reporte
        with self.page.expect_popup(timeout=20_000) as popup_info:
            frame.click("input[value='Imprimir']")
        report_page = popup_info.value
        report_page.wait_for_load_state("load")
        report_page.wait_for_timeout(1_000)
        
        # Capturar evidencias usando la funcionalidad de la clase base
        captured_files = {}
        timestamp = datetime.now().strftime('%H%M%S')
        
        try:
            # Capturar screenshot del reporte
            evidence_path = self._ensure_evidence_directory()
            screenshot_path = evidence_path / f"cm14_reporte_{tarjeta}_{timestamp}.png"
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
            final_screenshot = self.capture_screenshot(f"cm14_final_{tarjeta}_{timestamp}")
            captured_files['final_screenshot'] = final_screenshot
        except Exception as e:
            captured_files['final_error'] = f"Error capturando pantalla final: {str(e)}"
        
        # Asegurar que la pantalla principal esté visible
        self.page.wait_for_selector("input[placeholder='Opción']", timeout=10_000)
        
        return captured_files

    def validar_resultados(self, min_rows: int = 1) -> None:
        """Valida que la tabla de resultados contenga al menos `min_rows` filas."""
        rows = self.page.locator("table tr")
        assert rows.count() >= min_rows

    # --- Encapsulación de flujo de prueba completa ---
    def _discover_cards_from_search(self) -> list[str]:
        """Usa el buscador del iframe para listar tarjetas disponibles.

        Estrategia: limpia el campo de tarjeta, hace __doPostBack para
        refrescar la grilla vacia, y extrae tarjetas de las filas visibles.
        """
        frame = self._get_frame()
        cards: list[str] = []
        import re

        card_input_selectors = [
            "#ctl00_maincontent_TxtTarjeta",
            "#ctl00_maincontent_TxtNumeroTarjeta",
            "input[placeholder*='arjeta']",
            "input[name*='Tarjeta']",
            "input[name*='tarjeta']",
        ]

        # Limpiar input y disparar postback para cargar todas las tarjetas
        for inp_sel in card_input_selectors:
            try:
                inp = frame.locator(inp_sel)
                if inp.count() > 0:
                    inp.fill("")
                    try:
                        frame.evaluate("__doPostBack('ctl00$maincontent$TxtTarjeta','');")
                    except Exception:
                        pass
                    frame.wait_for_timeout(2000)
                    break
            except Exception:
                continue

        # Intentar hacer clic en icono de busqueda (lupa) en el iframe
        search_triggers = [
            "input[type='image']",
            "a img[src*='search'], a img[src*='lupa'], a img[src*='buscar']",
            "a[onclick*='Buscar'], a[onclick*='buscar']",
            "img[onclick*='Buscar'], img[onclick*='buscar']",
        ]
        for trigger in search_triggers:
            try:
                el = frame.locator(trigger).first
                if el.count() > 0 and el.is_visible():
                    el.click(force=True)
                    frame.wait_for_timeout(3000)
                    break
            except Exception:
                continue

        # Extraer numeros de tarjeta de todas las tablas visibles
        pattern = re.compile(r"\b\d{16,19}\b")
        for _ in range(2):
            rows = frame.locator("table tr, table td").all()
            for row in rows:
                try:
                    text = row.inner_text()
                    found = pattern.findall(text)
                    for num in found:
                        if num not in cards:
                            cards.append(num)
                except Exception:
                    continue
            if cards:
                break
            frame.wait_for_timeout(1000)

        if not cards:
            # Ultimo intento: buscar texto de tarjeta en cualquier parte del iframe
            full_text = ""
            try:
                full_text = frame.locator("body").inner_text()
            except Exception:
                pass
            found = pattern.findall(full_text)
            for num in found:
                if num not in cards:
                    cards.append(num)

        return cards

    def load_cards_from_csv(self, csv_path: str | None = None) -> list:
        """Carga la lista de tarjetas desde `csv_path` o runtime vars.

        Si no hay datos en CSV ni runtime, intenta descubrir tarjetas
        usando el buscador del iframe.
        """
        if csv_path is None:
            from cms_automation.utils.test_data import get_runtime_cards_csv
            runtime = get_runtime_cards_csv()
            if runtime:
                csv_path = runtime
            else:
                default = Path(__file__).resolve().parent.parent / "tests" / "data" / "cards.csv"
                csv_path = str(default)
        csv_file = Path(csv_path)
        cards: list[str] = []
        if csv_file.exists():
            with open(csv_file, newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'card_number' in row and row['card_number'].strip():
                        cards.append(row['card_number'].strip())

        if not cards:
            try:
                cards = self._discover_cards_from_search()
            except Exception:
                pass

        return cards

    def run_for_card(self, card_number: str) -> dict:
        """
        Ejecuta el flujo completo para una tarjeta específica.
        
        Args:
            card_number: Número de tarjeta a procesar
            
        Returns:
            dict: Información sobre el resultado de la ejecución
        """
        try:
            self.buscar_por_numero_en_frame(card_number)
            
            # Ejecutar captura de reporte
            captured_files = self.imprimir_y_capturar_report(card_number)
            
            return {
                'success': True,
                'card_number': card_number,
                'captured_files': captured_files
            }
            
        except Exception as e:
            return {
                'success': False,
                'card_number': card_number,
                'error': str(e)
            }

    def run_all_from_csv(self, csv_path: str | None = None) -> dict:
        """
        Carga tarjetas desde CSV y ejecuta el flujo para cada una.
        Si no hay tarjetas en CSV ni runtime, intenta descubrirlas del buscador.
        """
        cards = self.load_cards_from_csv(csv_path)

        if not cards:
            return {
                'total_cards': 0,
                'successful': [],
                'failed': [],
                'errors': [{'tarjeta': 'N/A', 'error': 'No se encontraron tarjetas en CSV ni en el buscador del iframe', 'row': 0}]
            }
        
        results = {
            'total_cards': len(cards),
            'successful': [],
            'failed': [],
            'errors': []
        }
        
        for i, card_number in enumerate(cards, 1):
            try:
                if not card_number or not card_number.strip():
                    raise ValueError(f"Tarjeta inválida en fila {i}")
                
                result = self.run_for_card(card_number.strip())
                
                if result['success']:
                    results['successful'].append({
                        'tarjeta': card_number.strip(),
                        'captured_files': result.get('captured_files', {})
                    })
                else:
                    error_info = {
                        'tarjeta': card_number or 'desconocida',
                        'error': result.get('error', 'Error desconocido'),
                        'row': i
                    }
                    results['failed'].append(error_info)
                    results['errors'].append(error_info)
                
            except Exception as e:
                error_info = {
                    'tarjeta': card_number or 'desconocida',
                    'error': str(e),
                    'row': i
                }
                results['failed'].append(error_info)
                results['errors'].append(error_info)
        
        return results
