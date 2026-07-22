import pytest

from cms_automation import conftest as conftest_module
from cms_automation.conftest import creds
from cms_automation.utils.selectors import LOGIN_BUTTON
from cms_automation.pages import login_page as login_page_module
from cms_automation.pages.login_page import LoginPage


class _Button:
    def __init__(self, calls):
        self.calls = calls

    def click(self):
        self.calls.append(("click",))

    @property
    def first(self):
        return self


class _FakePage:
    def __init__(self):
        self.calls = []

    def goto(self, url, **kwargs):
        self.calls.append(("goto", url, kwargs))

    def fill(self, selector, value):
        self.calls.append(("fill", selector, value))

    def locator(self, selector):
        self.calls.append(("locator", selector))
        return _Button(self.calls)

    def wait_for_load_state(self, state, timeout):
        self.calls.append(("wait_for_load_state", state, timeout))

    def wait_for_selector(self, selector, timeout):
        self.calls.append(("wait_for_selector", selector, timeout))


def test_login_fills_office_and_optional_module_before_submit():
    page = _FakePage()

    LoginPage(page, "https://cms.example").login(
        username="user1",
        password="secret",
        office="0001",
        module="CM14",
    )

    assert ("fill", "input[placeholder='Usuario']", "user1") in page.calls
    assert ("fill", "input[placeholder='Clave']", "secret") in page.calls
    assert ("fill", "input[placeholder='Oficina']", "0001") in page.calls
    assert ("fill", "input[placeholder='Modulo']", "CM14") in page.calls
    assert ("locator", LOGIN_BUTTON) in page.calls
    assert ("wait_for_selector", "#Sbar, input[placeholder='Opción']", 15_000) in page.calls


def test_creds_loads_office_and_module_from_config_and_env(monkeypatch):
    monkeypatch.setenv("ADMIN_USER", "env-user")
    monkeypatch.setenv("ADMIN_PASS", "env-pass")
    monkeypatch.setenv("ADMIN_OFFICE", "9999")
    monkeypatch.setenv("ADMIN_MODULE", "WS02")

    loaded = creds.__wrapped__(
        {
            "users": {
                "admin": {
                    "username": "yaml-user",
                    "password": "yaml-pass",
                    "office": "0001",
                    "module": "",
                }
            }
        }
    )

    assert loaded["admin"] == {
        "username": "env-user",
        "password": "env-pass",
        "office": "9999",
        "module": "WS02",
    }


def test_login_requires_office_when_calling_with_blank_office():
    page = _FakePage()

    with pytest.raises(ValueError, match="oficina"):
        LoginPage(page, "https://cms.example").login("user1", "secret", office="")


def test_login_open_waits_for_domcontentloaded_instead_of_full_load(monkeypatch):
    page = _FakePage()

    class _Expectation:
        def to_be_visible(self):
            page.calls.append(("visible",))

    monkeypatch.setattr(login_page_module, "expect", lambda locator: _Expectation())

    LoginPage(page, "https://cms.example/app/").open()

    assert (
        "goto",
        "https://cms.example/app/#/Login",
        {"wait_until": "domcontentloaded", "timeout": 30_000},
    ) in page.calls


def test_cms_probe_reports_reachable_when_login_shell_responds():
    calls = []

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    def fake_urlopen(request, timeout, context=None):
        calls.append((request.full_url, timeout, context))
        return _Response()

    ok, reason = conftest_module._probe_cms_reachable(
        "https://cms.example/ExtremeWebTs",
        timeout=5,
        ignore_https_errors=True,
        urlopen_func=fake_urlopen,
    )

    assert ok is True
    assert reason == ""
    assert calls[0][0] == "https://cms.example/ExtremeWebTs/"
    assert calls[0][1] == 5


def test_cms_probe_reports_unreachable_network_errors():
    def fake_urlopen(_request, timeout, context=None):
        raise OSError("timed out")

    ok, reason = conftest_module._probe_cms_reachable(
        "https://cms.example/ExtremeWebTs",
        timeout=5,
        ignore_https_errors=True,
        urlopen_func=fake_urlopen,
    )

    assert ok is False
    assert "timed out" in reason
