"""
Utilidades base para modulos ASP.NET WebForms embebidos en iframes.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PWTimeout

from cms_automation.utils.selectors import CommonSelectors, get_iframe_selector


class AppErrorDetected(Exception):
    """La pantalla del CMS mostro un error funcional visible."""


class BaseWebFormsPage:
    """Base liviana para Page Objects que trabajan dentro de iframes WebForms."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def get_module_frame(
        self,
        module_code: str,
        ready_selector: str | None = None,
        *,
        timeout: int = 30_000,
    ):
        """Espera el iframe del modulo y opcionalmente un control interno."""
        iframe = self.page.wait_for_selector(get_iframe_selector(module_code), timeout=timeout)
        frame = iframe.content_frame()
        if frame is None:
            raise RuntimeError(f"No se pudo obtener el frame de {module_code}")
        if ready_selector:
            frame.wait_for_selector(ready_selector, timeout=timeout)
        return frame

    def click_submit(
        self,
        frame,
        *,
        value: str | None = None,
        selector: str | None = None,
        timeout: int = 15_000,
    ) -> None:
        """Hace click en un submit WebForms por selector o por value visible."""
        submit_selector = selector or f"input[type='submit'][value='{value}']"
        control = frame.locator(submit_selector)
        control.wait_for(state="visible", timeout=timeout)
        control.click()

    def wait_for_error_or_ready(
        self,
        frame,
        ready_selector: str,
        *,
        timeout: int = 30_000,
    ) -> None:
        """Espera un estado listo y falla si aparece el banner de error comun."""
        frame.wait_for_selector(ready_selector, timeout=timeout)
        error = frame.locator(CommonSelectors.ERROR_BANNER)
        if error.count() > 0:
            raise AppErrorDetected("El CMS mostro un mensaje de error en pantalla")

    def capture_evidence(self, module_code: str, label: str, *, full_page: bool = True) -> str:
        """Captura evidencia con nombre consistente por modulo."""
        return self.capture_page_evidence(self.page, module_code, label, full_page=full_page)

    def capture_page_evidence(
        self,
        target_page,
        module_code: str,
        label: str,
        *,
        full_page: bool = True,
    ) -> str:
        """Captura evidencia de la pagina indicada con nombre consistente."""
        evidence_dir = Path("evidencias") / module_code.lower()
        evidence_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = evidence_dir / f"{module_code.lower()}_{label}_{timestamp}.png"
        target_page.screenshot(path=str(path), full_page=full_page)
        return str(path)

    def click_and_capture_popup(
        self,
        trigger,
        module_code: str,
        label: str,
        *,
        timeout: int = 15_000,
        optional: bool = True,
        close_popup: bool = True,
    ) -> str | None:
        """Hace click y captura el popup de reporte si se abre."""
        try:
            with self.page.expect_popup(timeout=timeout) as popup_info:
                trigger.click()
        except PWTimeout:
            if optional:
                return None
            raise

        popup = popup_info.value
        try:
            popup.wait_for_load_state("load")
        except Exception:
            pass
        try:
            popup.wait_for_timeout(1_000)
        except Exception:
            pass

        path = self.capture_page_evidence(popup, module_code, label)

        if close_popup:
            try:
                popup.close()
            except Exception:
                pass

        try:
            self.page.bring_to_front()
        except Exception:
            pass

        return path
