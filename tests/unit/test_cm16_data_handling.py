from pathlib import Path

import pytest

from cms_automation.pages.cm16_cuenta_page import CM16CuentaPage
from cms_automation.utils.test_data import DataUnavailable


def test_cm16_empty_accounts_csv_is_data_unavailable(tmp_path):
    csv_path = tmp_path / "accounts.csv"
    csv_path.write_text("cuenta,tipo\n", encoding="utf-8")

    cm16 = CM16CuentaPage(page=object())

    with pytest.raises(DataUnavailable, match="No se encontraron cuentas"):
        cm16.run_all_from_csv(str(csv_path))
