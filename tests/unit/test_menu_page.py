import pytest

from pages.menu_page import MenuPage


class _FakePage:
    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []

    def fill(self, selector: str, value: str) -> None:
        self.calls.append(("fill", selector, value))

    def click(self, selector: str, force: bool = False) -> None:
        self.calls.append(("click", selector, force))

    def wait_for_selector(self, selector: str, timeout: int) -> None:
        self.calls.append(("wait_for_selector", selector, timeout))


def test_open_module_normalizes_and_opens_valid_code():
    page = _FakePage()

    MenuPage(page).open_module(" cm35 ")

    assert page.calls == [
        ("fill", "#Sbar", "CM35"),
        ("click", "button.searchB", True),
        ("wait_for_selector", "iframe[name='iframe_CM35']", 30_000),
    ]


@pytest.mark.parametrize("module_code", ["", "CM3", "CM350", "../../CM35"])
def test_open_module_rejects_invalid_codes(module_code):
    page = _FakePage()

    with pytest.raises(ValueError, match="Codigo de modulo invalido"):
        MenuPage(page).open_module(module_code)

    assert page.calls == []
