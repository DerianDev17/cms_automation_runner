from cms_automation.runner_app.readiness import (
    browser_executable_available,
    evidence_storage_writable,
    readiness_status,
)


def test_readiness_reports_each_required_component(tmp_path):
    frontend_index = tmp_path / "frontend" / "index.html"
    frontend_index.parent.mkdir()
    frontend_index.write_text("<!doctype html>", encoding="utf-8")
    evidence_root = tmp_path / "evidencias"

    result = readiness_status(
        frontend_index=frontend_index,
        evidence_root=evidence_root,
        browser_checker=lambda: False,
    )

    assert result == {
        "status": "not_ready",
        "checks": {
            "frontend": True,
            "evidence_storage": True,
            "playwright_browser": False,
        },
    }
    assert not list(evidence_root.glob(".readiness-*.tmp"))


def test_evidence_readiness_rejects_file_as_storage_root(tmp_path):
    invalid_root = tmp_path / "evidencias"
    invalid_root.write_text("not-a-directory", encoding="utf-8")

    assert evidence_storage_writable(invalid_root) is False


def test_browser_readiness_detects_install_without_server_restart(
    monkeypatch, tmp_path
):
    executable = tmp_path / "chromium" / "chrome.exe"
    monkeypatch.setattr(
        "cms_automation.runner_app.readiness.playwright_browser_executable",
        lambda: executable,
    )

    assert browser_executable_available() is False

    executable.parent.mkdir()
    executable.touch()

    assert browser_executable_available() is True
