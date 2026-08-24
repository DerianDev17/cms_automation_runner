from pathlib import Path

import pytest

from pages.cm19_historial_page import CM19HistorialPage
from cms_automation.utils.test_data import DataUnavailable


def test_cm19_empty_card_file_is_data_unavailable(tmp_path: Path):
    cards = tmp_path / "cards.csv"
    cards.write_text("card_number\n", encoding="utf-8")

    with pytest.raises(DataUnavailable, match="No se encontraron tarjetas"):
        CM19HistorialPage(None).run_all_from_csv(str(cards))
