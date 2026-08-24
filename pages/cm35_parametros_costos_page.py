"""Page Object de CM35 - Parametros de Costos."""

from __future__ import annotations

import unicodedata

from playwright.sync_api import Page

from pages.base_webforms_page import BaseWebFormsPage
from utils.exceptions import ElementNotFoundError


def _normalize_ui_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    return " ".join(
        normalized.encode("ascii", "ignore").decode("ascii").casefold().split()
    )


class CM35ParametrosCostosPage(BaseWebFormsPage):
    """Modela la configuracion visible de tarifas de emision en CM35."""

    MODULE_CODE = "CM35"
    READY_CONTROL = "select, input[type='text'], input[type='number']"
    PARAMETER_SELECTS = "select:visible"
    VALUE_CONTROLS = (
        "input[type='text']:visible, "
        "input[type='number']:visible, "
        "textarea:visible"
    )

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def open_from_menu(self, menu_page) -> None:
        menu_page.open_module(self.MODULE_CODE)
        self.get_module_frame(self.MODULE_CODE, self.READY_CONTROL)

    def _get_frame(self):
        return self.get_module_frame(self.MODULE_CODE, self.READY_CONTROL)

    def inspect_configuration(self) -> dict[str, object]:
        """Lee la configuracion sin modificar tarifas globales del ambiente QA."""
        frame = self._get_frame()
        body_text = frame.locator("body").inner_text()
        normalized_text = _normalize_ui_text(body_text)
        if "cm35" not in normalized_text or "costos" not in normalized_text:
            raise ElementNotFoundError(
                "CM35 no mostro la pantalla esperada de Parametros de Costos"
            )

        parameter_controls = frame.locator(self.PARAMETER_SELECTS)
        parameters = parameter_controls.evaluate_all(
            """
            elements => elements.map((element, index) => {
                const selected = element.selectedOptions[0];
                return {
                    key: element.id || element.name || `select-${index}`,
                    selected_text: selected ? selected.text.trim() : '',
                    selected_value: selected ? selected.value : '',
                    option_count: element.options.length,
                    enabled: !element.disabled,
                };
            })
            """
        )

        value_controls = frame.locator(self.VALUE_CONTROLS)
        values = value_controls.evaluate_all(
            """
            elements => elements.map((element, index) => ({
                key: element.id || element.name || `field-${index}`,
                value: element.value || '',
                editable: !element.disabled && !element.readOnly,
            }))
            """
        )
        editable_values = [value for value in values if value["editable"]]

        return {
            "parameter_count": len(parameters),
            "selected_parameter_count": sum(
                bool(parameter["selected_text"]) and parameter["option_count"] > 0
                for parameter in parameters
            ),
            "value_control_count": len(values),
            "editable_value_count": len(editable_values),
            "read_only_value_count": len(values) - len(editable_values),
            "parameters": parameters,
            "values": values,
            "editable_values": editable_values,
        }

    def capture_final_state(self) -> str:
        """Guarda la vista final de CM35 como evidencia del caso."""
        return self.capture_evidence(self.MODULE_CODE, "parametros_costos_final")
