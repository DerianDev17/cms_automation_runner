"""
Page Object para el modulo CM70 - Solicitud Tarjetas Innominadas.
"""
from __future__ import annotations

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError


class CM70SolicitudInnominadaPage(BaseWebFormsPage):
    """Modela la pantalla CM70 - Solicitud Tarjetas Innominadas."""

    MODULE_CODE = "CM70"
    PRODUCT_SELECTORS = [
        "#ctl00_maincontent_CboProducto",
        "select[id*='Producto']",
    ]
    AMOUNT_SELECTORS = [
        "#ctl00_maincontent_TxtCantidad",
        "input[id*='Cantidad']",
    ]
    REQUEST_BUTTON_SELECTORS = [
        "#ctl00_maincontent_BtnSolicitar",
        "input[type='submit'][value='Solicitar']",
    ]

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_cm70()

    def _get_frame(self):
        return self.get_module_frame("CM70", "body")

    def _first_visible(self, frame, selectors: list[str]):
        for selector in selectors:
            loc = frame.locator(selector).first
            try:
                if loc.count() > 0 and loc.is_visible():
                    return loc
            except Exception:
                continue
        return None

    def _select_option_containing(self, combo, preferred_text: str) -> str | None:
        options = combo.locator("option")
        fallback_index = None
        fallback_label = None
        for index in range(options.count()):
            option = options.nth(index)
            label = option.inner_text().strip()
            if not label or "seleccione" in label.lower():
                continue
            if fallback_index is None:
                fallback_index = index
                fallback_label = label
            if preferred_text.lower() in label.lower():
                combo.select_option(index=index)
                return label
        if fallback_index is not None:
            combo.select_option(index=fallback_index)
            return fallback_label
        return None

    def seleccionar_producto_y_cantidad(self, producto: str = "TARJETA DEBITO", cantidad: str = "1") -> dict:
        frame = self._get_frame()
        selected_product = None
        product_combo = self._first_visible(frame, self.PRODUCT_SELECTORS)
        if product_combo is not None:
            try:
                selected_product = self._select_option_containing(product_combo, producto)
                frame.wait_for_timeout(500)
            except Exception:
                selected_product = None

        amount_input = self._first_visible(frame, self.AMOUNT_SELECTORS)
        if amount_input is None:
            raise ElementNotFoundError("CM70 no encontro el campo de cantidad")
        amount_input.fill(cantidad)
        frame.wait_for_timeout(500)
        return {"producto": selected_product or producto, "cantidad": cantidad}

    def solicitar(self) -> str | None:
        frame = self._get_frame()
        btn = self._first_visible(frame, self.REQUEST_BUTTON_SELECTORS)
        if btn is None:
            raise ElementNotFoundError("CM70 no encontro el boton Solicitar")
        btn.wait_for(state="visible", timeout=15_000)
        return self.click_and_capture_popup(btn, "CM70", "solicitud_innominada", timeout=20_000)

    def mensaje_resultado(self) -> str:
        frame = self._get_frame()
        try:
            frame.locator("text=Se han generado").first.wait_for(timeout=30_000)
        except Exception:
            pass
        try:
            return frame.locator("body").inner_text(timeout=10_000)
        except Exception:
            return ""

    def capture_evidencia(self, label: str = "solicitud") -> str:
        return self.capture_evidence("CM70", label)

    def run_single(self, producto: str = "TARJETA DEBITO", cantidad: str = "1") -> dict:
        datos = self.seleccionar_producto_y_cantidad(producto, cantidad)
        report_path = self.solicitar()
        message = self.mensaje_resultado()
        final_path = self.capture_evidencia("solicitud_final")
        success = bool(report_path) or "SE HAN GENERADO" in message.upper()
        return {
            "success": success,
            **datos,
            "message": message,
            "report_screenshot": report_path,
            "final_screenshot": final_path,
        }
