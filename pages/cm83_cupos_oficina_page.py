"""
Page Object para el módulo CM83 – Cupos por Oficina.
"""
from __future__ import annotations

from pathlib import Path
from datetime import datetime

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.selectors import CommonSelectors, get_iframe_selector
from utils.test_data import DataUnavailable
from utils.exceptions import ElementNotFoundError, ReportGenerationError


class CM83CuposOficinaPage(BaseWebFormsPage):
    """Modela la pantalla CM83 – Cupos por Oficina."""

    MODULE_CODE = "CM83"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm83()

    def _get_frame(self):
        return self.get_module_frame("CM83", "#ctl00_maincontent_BtnConsultar")

    def consultar_cupos(self, oficina: str | None = None) -> None:
        frame = self._get_frame()
        if oficina:
            frame.select_option("#ctl00_maincontent_CboOficina", label=oficina)
        frame.click("#ctl00_maincontent_BtnConsultar")
        self.page.wait_for_timeout(2_000)

    def capture_evidencia(self, label: str = "cupos") -> str:
        return self.capture_evidence("CM83", label)

    def run_single(self) -> None:
        self.consultar_cupos()
        self.capture_evidencia()
