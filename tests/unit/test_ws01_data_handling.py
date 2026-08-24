import pytest

from pages.ws01_movimientos_page import WS01MovimientosPage
from cms_automation.utils.test_data import DataUnavailable


def test_ws01_selects_the_first_non_placeholder_option():
    assert WS01MovimientosPage._first_meaningful_option(
        ["", "Seleccione", "RED COONECTA"]
    ) == 2


def test_ws01_rejects_a_list_without_real_origins():
    with pytest.raises(DataUnavailable, match="redes de origen"):
        WS01MovimientosPage._first_meaningful_option(["", "Seleccione"])
