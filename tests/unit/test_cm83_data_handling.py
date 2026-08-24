import pytest

from pages.cm83_cupos_oficina_page import CM83CuposOficinaPage
from cms_automation.utils.test_data import DataUnavailable


def test_cm83_missing_bin_model_is_data_unavailable():
    page_object = CM83CuposOficinaPage(None)
    page_object.inspect_configuration = lambda: {
        "success": True,
        "missing_model": True,
    }
    page_object.capture_evidencia = lambda: "cm83.png"

    with pytest.raises(DataUnavailable, match="no tiene modelos"):
        page_object.run_single()
