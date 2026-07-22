"""
Page Object para el módulo CM86 – Impresión Tarjetas Innominadas.
"""
from __future__ import annotations

from pathlib import Path
from datetime import datetime

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.selectors import CommonSelectors, get_iframe_selector
from utils.test_data import DataUnavailable
from utils.exceptions import ElementNotFoundError, ReportGenerationError


class CM86ImpresionInnominadaPage(BaseWebFormsPage):
    """Modela la pantalla CM86 – Impresión Tarjetas Innominadas."""

    MODULE_CODE = "CM86"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm86()

    def _get_frame(self):
        return self.get_module_frame("CM86", "#ctl00_maincontent_BtnImprimir")

    def seleccionar_lote(self, lote: str | None = None) -> None:
        frame = self._get_frame()
        if lote:
            frame.select_option("#ctl00_maincontent_CboLote", label=lote)

    def imprimir_y_capturar(self) -> str | None:
        frame = self._get_frame()

        with self.page.expect_popup() as popup_info:
            frame.click("#ctl00_maincontent_BtnImprimir")

        report_page = popup_info.value
        report_page.wait_for_load_state("load")
        report_page.wait_for_timeout(1_000)

        evidence_path = None
        try:
            evidence_path = self.capture_evidence("CM86", "impresion")
        except Exception:
            pass

        report_page.close()
        self.page.bring_to_front()

        return evidence_path

    def capture_evidencia(self, label: str = "impresion") -> str:
        return self.capture_evidence("CM86", label)

    def run_single(self) -> None:
        self.seleccionar_lote()
        self.imprimir_y_capturar()
        self.capture_evidencia("final")
