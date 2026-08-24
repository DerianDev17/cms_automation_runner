"""
Page Object para el módulo CM83 – Cupos por Oficina.
"""
from __future__ import annotations

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from cms_automation.utils.test_data import DataUnavailable
from utils.exceptions import ElementNotFoundError


class CM83CuposOficinaPage(BaseWebFormsPage):
    """Modela la pantalla CM83 – Cupos por Oficina."""

    MODULE_CODE = "CM83"
    READY_CONTROL = "select, input[type='text'], input[type='number']"
    MISSING_MODEL_MESSAGE = "no existen modelos definidos o asignados al bin"

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm83()

    def _get_frame(self):
        return self.get_module_frame(self.MODULE_CODE, self.READY_CONTROL)

    def inspect_configuration(self) -> dict[str, object]:
        frame = self._get_frame()
        body_text = frame.locator("body").inner_text()
        normalized = " ".join(body_text.casefold().split())
        if "cm83" not in normalized or "cupos por oficina" not in normalized:
            raise ElementNotFoundError("CM83 no mostro la pantalla esperada")
        return {
            "success": True,
            "select_count": frame.locator("select:visible").count(),
            "value_count": frame.locator(
                "input[type='text']:visible, input[type='number']:visible"
            ).count(),
            "missing_model": self.MISSING_MODEL_MESSAGE in normalized,
            "body_text": body_text,
        }

    def capture_evidencia(self, label: str = "cupos") -> str:
        return self.capture_evidence("CM83", label)

    def run_single(self) -> dict[str, object]:
        result = self.inspect_configuration()
        result["evidence"] = self.capture_evidencia()
        if result["missing_model"]:
            raise DataUnavailable(
                "CM83 no tiene modelos definidos o asignados al BIN en QA"
            )
        return result
