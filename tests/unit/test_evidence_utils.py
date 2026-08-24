from pathlib import Path

import conftest as pytest_config

from cms_automation.pages.base_webforms_page import BaseWebFormsPage
from cms_automation.utils import evidence


class _ScreenshotPage:
    def screenshot(self, path, full_page):
        Path(path).write_bytes(b"evidence")


def test_evidence_root_is_isolated_by_runner_run_and_module(tmp_path, monkeypatch):
    configured_root = tmp_path / "runner-evidence"
    monkeypatch.setenv("CMS_RUNNER_EVIDENCE_DIR", str(configured_root))
    monkeypatch.setenv("RUN_ID", "20260824_120000_deadbeef")
    monkeypatch.setenv("MODULE_CODE", "CM07")

    root = evidence.resolve_evidence_root()

    assert root == configured_root / "20260824_120000_deadbeef" / "CM07"


def test_configured_evidence_directory_is_exact_without_runner_id(tmp_path, monkeypatch):
    configured_directory = tmp_path / "assistant-run" / "CM35"
    monkeypatch.setenv("CMS_RUNNER_EVIDENCE_DIR", str(configured_directory))
    monkeypatch.delenv("RUN_ID", raising=False)
    monkeypatch.delenv("MODULE_CODE", raising=False)

    assert evidence.resolve_evidence_root() == configured_directory


def test_webforms_evidence_uses_isolated_runner_directory(tmp_path, monkeypatch):
    configured_root = tmp_path / "runner-evidence"
    monkeypatch.setenv("CMS_RUNNER_EVIDENCE_DIR", str(configured_root))
    monkeypatch.setenv("RUN_ID", "20260824_120000_deadbeef")
    monkeypatch.setenv("MODULE_CODE", "CM07")

    path = BaseWebFormsPage(_ScreenshotPage()).capture_evidence("CM07", "resultado")

    evidence_path = Path(path)
    assert evidence_path.is_file()
    assert evidence_path.parent == configured_root / "20260824_120000_deadbeef" / "CM07"
    assert evidence_path.name.startswith("cm07_resultado_")


def test_pytest_artifacts_use_runner_directory_without_case_id(tmp_path, monkeypatch):
    configured_root = tmp_path / "runner-evidence"
    monkeypatch.setenv("CMS_RUNNER_EVIDENCE_DIR", str(configured_root))
    monkeypatch.setenv("RUN_ID", "20260824_120000_deadbeef")
    monkeypatch.setenv("MODULE_CODE", "CM07")
    monkeypatch.delenv("CASE_ID", raising=False)

    assert pytest_config._runner_evidence_base() == (
        configured_root / "20260824_120000_deadbeef" / "CM07"
    )
