import pytest

from cms_automation.pages.cm06_mantenimiento_page import CM06MantenimientoPage
from cms_automation.utils.test_data import DataUnavailable


def test_run_single_preserves_missing_test_data(monkeypatch):
    page_object = CM06MantenimientoPage(page=None)

    def missing_card():
        raise DataUnavailable("No hay tarjetas QA")

    monkeypatch.setattr(page_object, "load_card_from_runtime", missing_card)

    with pytest.raises(DataUnavailable, match="No hay tarjetas QA"):
        page_object.run_single()
