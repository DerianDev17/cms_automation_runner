"""
Page Object para el módulo **CM46 – Reporte de Lotes Pendientes**. Permite
visualizar los lotes de tarjetas que están en proceso o pendientes de
procesamiento【547172095933312†L235-L239】.
"""

from playwright.sync_api import Page, expect
import csv
from pathlib import Path

from cms_automation.pages.base_webforms_page import BaseWebFormsPage
from cms_automation.utils.evidence import capture_screenshot, timestamped_filename
from utils.exceptions import ReportGenerationError


class CM46LotesPendientesPage(BaseWebFormsPage):
    """Modela la pantalla CM46 – Reporte de Lotes Pendientes."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm46()
        # Esperar al iframe del módulo para mayor robustez
        self.page.wait_for_selector("iframe[name='iframe_CM46']", timeout=30_000)

    def _get_frame(self):
        iframe_el = self.page.wait_for_selector("iframe[name='iframe_CM46']", timeout=30_000)
        frame = iframe_el.content_frame()
        if frame is None:
            raise RuntimeError("No se pudo obtener el frame de CM46")
        return frame

    def generar_reporte(self) -> None:
        """Genera el reporte de lotes pendientes."""
        frame = self._get_frame()
        # Marcar listar todos los lotes pendientes si existe el checkbox
        try:
            frame.check("#ctl00_maincontent_ChkTodos")
        except Exception:
            pass

        # Hacer click en Generar y esperar resultados en la tabla (si aplica)
        try:
            # El botón Generar puede estar en el frame o en la página principal
            gen = frame.locator("button:has-text('Generar')")
            gen.wait_for(state="visible", timeout=5_000)
            gen.click()
        except Exception:
            try:
                self.page.click("button:has-text('Generar')")
            except Exception:
                pass

        # esperar a que la tabla tenga filas o deje un mensaje
        try:
            frame.wait_for_selector("table tr", timeout=5_000)
        except Exception:
            # puede que no existan filas y se muestre un mensaje
            pass

    @staticmethod
    def _is_empty_result(body_text: str) -> bool:
        return "no existen tarjetas pendientes" in (body_text or "").casefold()

    def generar_y_capturar(self) -> dict[str, object]:
        """Genera el reporte e intenta capturar el PDF; si no hay lotes pendientes, captura la pantalla con el mensaje.

        Maneja ambos casos:
        - Si aparece popup PDF: captura y espera "Reporte Concluido"
        - Si no hay lotes: detecta el texto "No existen tarjetas Pendientes." y captura evidencia
        """
        frame = self._get_frame()

        # Marcar listar todos los lotes
        try:
            frame.check("#ctl00_maincontent_ChkTodos")
        except Exception:
            pass

        # Preparar el control imprimir/aceptar
        imprimir = frame.locator("#ctl00_maincontent_BtnImprimir:not([disabled])")
        try:
            imprimir.wait_for(state="visible", timeout=5_000)
        except Exception:
            # Si no hay botón visible, revisar si hay mensaje de 'no existen'
            try:
                frame.wait_for_selector("text=No existen tarjetas Pendientes.", timeout=2_000)
                capture_screenshot(self.page, timestamped_filename("cm46_no_lotes"))
                return
            except Exception:
                capture_screenshot(self.page, timestamped_filename("cm46_error"))
                raise

        report_path = self.click_and_capture_popup(
            imprimir,
            "CM46",
            "reporte",
            timeout=5_000,
            optional=True,
        )
        result_path = self.capture_evidence("CM46", "resultado")
        body_text = frame.locator("body").inner_text()
        empty = self._is_empty_result(body_text)
        if report_path is None and not empty:
            raise ReportGenerationError(
                "CM46 no abrio el reporte ni mostro un estado vacio reconocido"
            )
        return {
            "success": True,
            "empty": empty,
            "report_screenshot": report_path,
            "result_screenshot": result_path,
        }

    def load_cards_from_csv(self, csv_path: str | None = None) -> list:
        if csv_path is None:
            default = Path(__file__).resolve().parent.parent / "tests" / "data" / "cards.csv"
            csv_path = str(default)
        csv_file = Path(csv_path)
        if not csv_file.exists():
            return []
        cards = []
        with open(csv_file, newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'card_number' in row and row['card_number'].strip():
                    cards.append(row['card_number'].strip())
        return cards

    def run_for_card(self, card_number: str) -> None:
        # Algunos flujos de CM46 no requieren tarjeta, pero permitimos pasar una si se desea
        self.generar_y_capturar()
        self.descargar_excel()

    def run_all_from_csv(self, csv_path: str | None = None) -> None:
        # Ejecuta el flujo principal (sin tarjeta) y luego intenta descargar
        self.generar_y_capturar()
        self.descargar_excel()

    def descargar_excel(self) -> None:
        """Descarga el reporte en formato Excel."""
        frame = None
        try:
            frame = self._get_frame()
        except Exception:
            pass

        tried = False
        if frame is not None:
            try:
                btn = frame.locator("button:has-text('Exportar')")
                btn.wait_for(state="visible", timeout=5_000)
                btn.click()
                tried = True
            except Exception:
                tried = False

        if not tried:
            try:
                btn2 = self.page.locator("button:has-text('Exportar')")
                btn2.wait_for(state="visible", timeout=5_000)
                btn2.click()
                tried = True
            except Exception:
                tried = False

        if not tried:
            try:
                capture_screenshot(self.page, timestamped_filename("cm46_no_export"))
            except Exception:
                pass
