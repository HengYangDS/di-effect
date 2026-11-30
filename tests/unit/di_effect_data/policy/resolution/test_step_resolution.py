"""Tests for step metadata resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.policy.resolution.step import resolve_step_metadata

# ============================================================================
# Tests
# ============================================================================


def test_resolve_step_metadata_conflicts_and_precedence() -> None:
    pipeline_meta = {
        "trigger.type": "event",
        "trigger.source": "dataset",
        "trigger.event": "orders",
        "backfill.window": "2024-01-01/2024-01-02",
        "backfill.event_window": "PT6H",
        "backfill.max_runs": 10,
        "sla.max_duration_s": 120,
    }
    step_meta = {
        "resource.concurrency": 4,
    }
    resolved, issues = resolve_step_metadata(
        pipeline_meta,
        step_meta,
        defaults={"resource.queue": "etl"},
        step_timeout_s=30,
        strict=False,
    )
    assert resolved["backfill.max_runs"] == 4
    assert resolved["sla.max_duration_s"] == 30
    assert resolved["resource.queue"] == "etl"
    assert "backfill.window" not in resolved

    warning_keys = [issue.key for issue in issues if issue.level == "warning"]
    assert "backfill.max_runs" in warning_keys
    assert "sla.max_duration_s" in warning_keys


def test_resolve_step_metadata_strict_errors() -> None:
    pipeline_meta = {
        "backfill.max_runs": 5,
        "sla.max_duration_s": 120,
    }
    step_meta = {
        "resource.concurrency": 1,
    }
    _, issues = resolve_step_metadata(
        pipeline_meta,
        step_meta,
        step_timeout_s=60,
        strict=True,
    )
    assert any(issue.level == "error" for issue in issues)


def test_resolve_step_metadata_applies_lower_bounds() -> None:
    pipeline_meta = {
        "resource.concurrency": 2,
        "cache.ttl_s": 120,
    }
    step_meta = {
        "resource.concurrency": 5,
        "cache.ttl_s": 30,
    }
    resolved, _ = resolve_step_metadata(pipeline_meta, step_meta, strict=False)
    assert resolved["resource.concurrency"] == 2
    assert resolved["cache.ttl_s"] == 30


def test_resolve_step_metadata_reports_no_lower_bound_issue_without_lowering() -> None:
    pipeline_meta = {"backfill.max_runs": 4, "sla.max_duration_s": 30}
    step_meta = {"resource.concurrency": 4}

    _, issues = resolve_step_metadata(pipeline_meta, step_meta, step_timeout_s=60, strict=True)

    lower_bounds = {"backfill.max_runs", "sla.max_duration_s"}
    assert not [issue for issue in issues if issue.key in lower_bounds]


def test_resolve_step_metadata_reports_each_lowered_value_once() -> None:
    pipeline_meta = {"backfill.max_runs": 8, "sla.max_duration_s": 90}
    step_meta = {"resource.concurrency": 4}

    _, issues = resolve_step_metadata(pipeline_meta, step_meta, step_timeout_s=60, strict=False)

    assert sorted(issue.key for issue in issues) == ["backfill.max_runs", "sla.max_duration_s"]
