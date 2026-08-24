from utils.execution_policy import mutation_guard_reason


def test_read_only_marker_is_not_blocked():
    assert mutation_guard_reason({"cm35"}, "") is None


def test_mutating_marker_requires_explicit_opt_in():
    reason = mutation_guard_reason({"cm10"}, "")

    assert reason is not None
    assert "CM10 cambia estado" in reason
    assert "CMS_ALLOW_MUTATIONS=1" in reason


def test_mutating_marker_accepts_normalized_truthy_opt_in():
    assert mutation_guard_reason({"cm10"}, " TrUe ") is None


def test_any_mutating_marker_blocks_a_combined_case():
    reason = mutation_guard_reason({"smoke", "cm63"}, "off")

    assert reason is not None
    assert reason.startswith("CM63")
