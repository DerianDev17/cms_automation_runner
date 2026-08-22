import json

from cms_automation.runner_app.evidence_retention import (
    prune_completed_evidence_runs,
)


def _completed_run(root, run_id: str):
    run_directory = root / run_id
    run_directory.mkdir(parents=True)
    (run_directory / "summary.json").write_text(
        json.dumps({"run_id": run_id, "results": []}),
        encoding="utf-8",
    )
    return run_directory


def test_retention_removes_only_old_completed_runner_directories(tmp_path):
    evidence_root = tmp_path / "evidencias"
    oldest = _completed_run(evidence_root, "20260819_120000_aaaaaaaa")
    _completed_run(evidence_root, "20260820_120000_bbbbbbbb")
    newest = _completed_run(evidence_root, "20260821_120000_cccccccc")
    active = evidence_root / "20260822_120000_dddddddd"
    active.mkdir()
    foreign = _completed_run(evidence_root, "manual-report")

    removed = prune_completed_evidence_runs(evidence_root, max_runs=2)

    assert removed == [oldest.name]
    assert not oldest.exists()
    assert newest.exists()
    assert active.exists()
    assert foreign.exists()


def test_retention_does_nothing_for_missing_root(tmp_path):
    assert prune_completed_evidence_runs(tmp_path / "missing", max_runs=10) == []
