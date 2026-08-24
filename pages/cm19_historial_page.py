"""
Page Object para el modulo **CM19 - Historial de Tarjetas**. Permite
consultar el historial de transacciones o estados de una tarjeta a lo
largo del tiempo.
"""

from playwright.sync_api import Page, expect
from datetime import date, timedelta
import csv
from pathlib import Path

from cms_automation.utils.evidence import capture_screenshot, timestamped_filename
from cms_automation.utils.test_data import DataUnavailable


class CM19HistorialPage:
    """Modela la pantalla CM19 - Historial de Tarjetas."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.frame = None

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm19()
        expect(self.page.locator("iframe[name='iframe_CM19']")).to_be_visible()
        iframe_el = self.page.wait_for_selector("iframe[name='iframe_CM19']", timeout=30_000)
        self.frame = iframe_el.content_frame()
        if self.frame is None:
            raise RuntimeError("No se pudo obtener el frame de CM19")

    def _get_frame(self):
        if self.frame is not None:
            return self.frame
        iframe_el = self.page.wait_for_selector("iframe[name='iframe_CM19']", timeout=30_000)
        frame = iframe_el.content_frame()
        if frame is None:
            raise RuntimeError("No se pudo obtener el frame de CM19")
        self.frame = frame
        return frame

    def buscar_por_numero(self, numero_tarjeta: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_TxtTarjeta", numero_tarjeta)
        frame.evaluate("__doPostBack('ctl00$maincontent$TxtTarjeta','');")
        frame.wait_for_timeout(2_000)
        frame.wait_for_selector("#ctl00_maincontent_TxtTarjeta[value*='XXXX']", timeout=10_000)

    def set_fechas(self, fecha_inicio: str, fecha_fin: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_FecInicial", fecha_inicio)
        frame.fill("#ctl00_maincontent_FecFinal", fecha_fin)
        frame.wait_for_timeout(500)

    def imprimir_y_capturar_report(self, screenshot_report_path: str = "screenshot_cm19_report.png",
                                   screenshot_result_path: str = "screenshot_cm19_main.png") -> None:
        frame = self._get_frame()
        btn_imprimir = frame.locator("#ctl00_maincontent_BtnImprimir:not([disabled])")
        btn_imprimir.wait_for(state="visible", timeout=30_000)

        with self.page.expect_popup() as popup_info:
            btn_imprimir.click()
        report = popup_info.value
        report.wait_for_load_state("load")
        report.wait_for_timeout(1_000)
        try:
            report.screenshot(path=capture_screenshot(report, timestamped_filename("cm19_report")), full_page=True)
        except Exception:
            pass
        report.close()

        self.page.bring_to_front()
        try:
            btn_imprimir.click()
        except Exception:
            pass
        self.page.wait_for_timeout(1_000)
        try:
            capture_screenshot(self.page, timestamped_filename("cm19_main"))
        except Exception:
            pass

    def validar_resultados(self, min_rows: int = 1) -> None:
        frame = self._get_frame()
        rows = frame.locator("table tr")
        frame.wait_for_timeout(500)
        count = rows.count()
        assert count >= min_rows, f"Se esperaban al menos {min_rows} filas, pero se encontraron {count}"

    def load_cards_from_csv(self, csv_path: str | None = None) -> list:
        if csv_path is None:
            from cms_automation.utils.test_data import get_runtime_cards_csv
            runtime = get_runtime_cards_csv()
            if runtime:
                csv_path = runtime
            else:
                default = Path(__file__).resolve().parent.parent / "tests" / "data" / "cards.csv"
                csv_path = str(default)
        csv_file = Path(csv_path)
        if not csv_file.exists():
            raise FileNotFoundError(f"CSV de tarjetas no encontrado: {csv_file}")

        cards = []
        with open(csv_file, newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'card_number' in row and row['card_number'].strip():
                    cards.append(row['card_number'].strip())
        return cards

    def run_for_card(self, numero_tarjeta: str, days: int = 15) -> None:
        fecha_fin = date.today()
        fecha_inicio = fecha_fin - timedelta(days=days)
        fmt = lambda d: d.strftime("%Y/%m/%d")

        self.buscar_por_numero(numero_tarjeta)
        self.set_fechas(fmt(fecha_inicio), fmt(fecha_fin))
        self.imprimir_y_capturar_report(
            screenshot_report_path=f"screenshot_cm19_report.png",
            screenshot_result_path=f"screenshot_cm19_main.png",
        )
        try:
            self.validar_resultados(min_rows=1)
        except AssertionError:
            try:
                capture_screenshot(self.page, timestamped_filename(f"cm19_error_{numero_tarjeta}"))
            except Exception:
                pass
            raise

    def run_all_from_csv(self, csv_path: str | None = None, days: int = 15) -> None:
        cards = self.load_cards_from_csv(csv_path)
        if not cards:
            raise DataUnavailable("No se encontraron tarjetas en el CSV")
        for c in cards:
            self.run_for_card(c, days=days)
