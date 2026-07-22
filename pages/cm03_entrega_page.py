"""
Page Object para el módulo CM03 – Entrega de Tarjetas.
"""
from __future__ import annotations

import csv as csv_module
from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.test_data import get_runtime_cards_csv, DataUnavailable


class CM03EntregaPage(BaseWebFormsPage):
    """Modela la pantalla CM03 – Entrega de Tarjetas."""

    MODULE_CODE = "CM03"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm03()

    def _get_frame(self):
        return self.get_module_frame("CM03", "#ctl00_maincontent_BtnConsultar")

    def buscar_tarjeta(self, numero_tarjeta: str) -> None:
        frame = self._get_frame()
        frame.fill("#ctl00_maincontent_TxtNumeroTarjeta", numero_tarjeta)
        frame.click("#ctl00_maincontent_BtnConsultar")
        self.page.wait_for_timeout(2_000)

    def entregar(self) -> str | None:
        frame = self._get_frame()
        btn = frame.locator("#ctl00_maincontent_BtnEntregar")
        btn.wait_for(state="visible", timeout=15_000)
        return self.click_and_capture_popup(btn, "CM03", "reporte_entrega", timeout=15_000)

    def mensaje_resultado(self) -> str:
        frame = self._get_frame()
        try:
            frame.locator("text=ENTREGADA CORRECTAMENTE").first.wait_for(timeout=30_000)
        except Exception:
            pass
        return frame.locator("body").inner_text(timeout=10_000)

    def capture_evidencia(self, label: str = "entrega") -> str:
        return self.capture_evidence("CM03", label)

    def run_single(self) -> dict:
        csv_path = get_runtime_cards_csv()
        if not csv_path:
            raise DataUnavailable("No hay tarjetas definidas en TEST_CARDS para CM03")

        with open(csv_path, newline="") as f:
            reader = csv_module.DictReader(f)
            first = next(reader, None)
            if first is None or not first.get("card_number", "").strip():
                raise DataUnavailable("No se encontraron tarjetas en el CSV para CM03")
            tarjeta = first["card_number"].strip()

        self.buscar_tarjeta(tarjeta)
        report_path = self.entregar()
        message = self.mensaje_resultado()
        evidence_path = self.capture_evidencia("entrega_final")
        success = "ENTREGADA CORRECTAMENTE" in message.upper()
        return {
            "success": success,
            "card_number": tarjeta,
            "message": message,
            "report_screenshot": report_path,
            "final_screenshot": evidence_path,
        }
