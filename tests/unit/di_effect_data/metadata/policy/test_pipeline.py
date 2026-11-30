"""Tests for pipeline-level metadata policy semantics."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.metadata.policy.evaluation import validate_policy_semantics
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.workflow import validate_metadata

# ============================================================================
# Tests
# ============================================================================


def test_validate_policy_semantics_empty_metadata() -> None:
    issues = validate_policy_semantics({}, scope="pipeline", strict=False)
    assert issues == []


def test_validate_pipeline_semantics_trigger_and_backfill() -> None:
    issues = validate_metadata(
        {
            "trigger.type": "event",
            "backfill.max_runs": 0,
            "backfill.dedup_key": "event_id",
            "lifecycle.retention_days": 0,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    messages = [issue.message for issue in issues]
    assert any("trigger.source is required" in msg for msg in messages)
    assert any("trigger.event is required" in msg for msg in messages)
    assert any("backfill.window or backfill.event_window" in msg for msg in messages)
    assert any("backfill.dedup_key requires backfill.event_window" in msg for msg in messages)
    assert any("backfill.max_runs must be positive" in msg for msg in messages)
    assert any("lifecycle.retention_days must be positive" in msg for msg in messages)

    issues = validate_metadata(
        {
            "trigger.type": "schedule",
            "trigger.event": "orders",
            "backfill.event_window": "PT6H",
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    messages = [issue.message for issue in issues]
    assert any("trigger.event requires trigger.type=event" in msg for msg in messages)
    assert any("backfill.event_window requires trigger.type=event" in msg for msg in messages)


def test_validate_pipeline_semantics_accepts_valid_event_backfill() -> None:
    issues = validate_metadata(
        {
            "trigger.type": "event",
            "trigger.source": "dataset",
            "trigger.event": "orders",
            "backfill.window": "2024-01-01/2024-01-02",
            "backfill.max_runs": 1,
            "lifecycle.retention_days": 7,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    assert issues == []


def test_validate_pipeline_semantics_warns_on_event_window_override() -> None:
    issues = validate_metadata(
        {
            "trigger.type": "event",
            "trigger.source": "dataset",
            "trigger.event": "orders",
            "backfill.window": "2024-01-01/2024-01-02",
            "backfill.event_window": "PT6H",
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=False,
        scope="pipeline",
    )
    assert any("overrides backfill.window" in issue.message for issue in issues)
    assert any(issue.level == "warning" for issue in issues)


def test_validate_pipeline_semantics_strict_override_is_error() -> None:
    issues = validate_metadata(
        {
            "trigger.type": "event",
            "trigger.source": "dataset",
            "trigger.event": "orders",
            "backfill.window": "2024-01-01/2024-01-02",
            "backfill.event_window": "PT6H",
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    assert any("overrides backfill.window" in issue.message for issue in issues)
    assert any(issue.level == LEVEL_ERROR for issue in issues)
