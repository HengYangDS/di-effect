"""Tests for metadata validation workflow."""

# ============================================================================
# Imports
# ============================================================================

import attrs

from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.metadata.registry.defaults import ALLOW_ALL_METADATA_REGISTRY
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.registry.definitions.profiles import RegistryRequirements
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING
from di_effect_data.metadata.validation.workflow import validate_metadata

# ============================================================================
# Tests
# ============================================================================


def test_validation_issue_to_dict() -> None:
    issue = ValidationIssue(level="error", message="bad", key="x")
    assert issue.to_dict() == {
        "message": "bad",
        "code": None,
        "path": [],
        "meta": {},
        "level": "error",
        "key": "x",
    }


def test_validate_metadata_reports_invalid_keys() -> None:
    issues = validate_metadata(
        {1: "x", "Policy.retry": 1},
        registry=None,
        strict=True,
        scope="pipeline",
    )
    messages = [issue.message for issue in issues]
    assert any("metadata key must be a string" in msg for msg in messages)
    assert any("metadata key must be lower-case" in msg for msg in messages)
    assert any(issue.level == LEVEL_ERROR for issue in issues)


def test_validate_metadata_unknown_keys_warning() -> None:
    issues = validate_metadata(
        {"custom.flag": True},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=False,
        scope="pipeline",
    )
    warnings = [issue for issue in issues if issue.level == "warning"]
    assert len(warnings) == 1
    assert warnings[0].key == "custom.flag"


def test_validate_metadata_unknown_keys_strict() -> None:
    issues = validate_metadata(
        {"custom.flag": True},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    assert any(issue.level == "error" for issue in issues)


def test_validate_metadata_type_mismatch() -> None:
    issues = validate_metadata(
        {"audit.sink": 123},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    assert any("must be a string" in issue.message for issue in issues)


def test_validate_metadata_scope_mismatch() -> None:
    issues = validate_metadata(
        {"audit.sink": "sink"},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="step",
    )
    assert any("scope" in issue.message for issue in issues)


def test_validate_metadata_profile_required_keys() -> None:
    issues = validate_metadata(
        {"audit.sink": "sink"},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
        profile="governance",
    )
    assert any("missing required metadata key" in issue.message for issue in issues)


def test_allow_all_registry_accepts_unknown_key() -> None:
    issues = validate_metadata(
        {"custom.flag": True},
        registry=ALLOW_ALL_METADATA_REGISTRY,
        strict=False,
        scope="pipeline",
    )
    assert issues == []


def test_validate_metadata_invalid_scope_returns_error() -> None:
    issues = validate_metadata(
        {"audit.sink": "sink"},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="bad",
    )
    assert any("scope" in issue.message for issue in issues)


def test_validate_metadata_type_errors_pipeline() -> None:
    issues = validate_metadata(
        {
            "audit.sink": 1,
            "lineage.emit": "yes",
            "obs.freshness_sla_s": True,
            "partition.granularity": "year",
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    messages = [issue.message for issue in issues]
    assert any("audit.sink' must be a string" in msg for msg in messages)
    assert any("lineage.emit' must be a boolean" in msg for msg in messages)
    assert any("obs.freshness_sla_s' must be an integer" in msg for msg in messages)
    assert any("partition.granularity' must be one of" in msg for msg in messages)


def test_validate_metadata_type_errors_step() -> None:
    issues = validate_metadata(
        {
            "cache.enabled": "yes",
            "cache.ttl_s": True,
            "resource.cpu": "high",
            SQL_PARAMS: ["x"],
            "quality.checks": ["ok", 1],
            "obs.drift.threshold": "bad",
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="step",
    )
    messages = [issue.message for issue in issues]
    assert any("cache.enabled' must be a boolean" in msg for msg in messages)
    assert any("cache.ttl_s' must be an integer" in msg for msg in messages)
    assert any("resource.cpu' must be a number" in msg for msg in messages)
    assert any(f"'{SQL_PARAMS}' must be a mapping" in msg for msg in messages)
    assert any("quality.checks' must be a list of strings" in msg for msg in messages)
    assert any("obs.drift.threshold' must be a number" in msg for msg in messages)


def test_validate_metadata_valid_types() -> None:
    issues = validate_metadata(
        {
            "audit.sink": "openlineage",
            "lineage.emit": True,
            "obs.freshness_sla_s": 120,
            "partition.granularity": "day",
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    assert issues == []

    issues = validate_metadata(
        {
            "cache.enabled": True,
            "cache.ttl_s": 10,
            "resource.cpu": 1.5,
            SQL_PARAMS: {"ds": "2024-01-01"},
            "quality.checks": ["row_count"],
            "obs.drift.threshold": 0.2,
            "obs.volume.min": 10,
            "obs.volume.max": 20,
        },
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="step",
    )
    assert issues == []

    issues = validate_metadata(
        {"trigger.type": 1},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
    )
    assert any("must be a string" in issue.message for issue in issues)

    issues = validate_metadata(
        {"quality.checks": "row_count"},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="step",
    )
    assert any("must be a list of strings" in issue.message for issue in issues)


def test_validate_metadata_profile_unknown_profile() -> None:
    issues = validate_metadata(
        {"audit.sink": "sink"},
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        scope="pipeline",
        profile="missing",
    )
    assert any("validation profile" in issue.message for issue in issues)


def test_validate_required_keys_scope_mismatch_and_missing_key() -> None:
    registry_missing = MetadataRegistry(
        version="1.0",
        keys={},
        profiles={"test": RegistryRequirements(name="test", required=("missing.key",))},
        strict=False,
    )
    issues = validate_metadata(
        {"audit.sink": "openlineage"},
        registry=registry_missing,
        strict=True,
        scope="pipeline",
        profile="test",
    )
    assert all("missing required metadata key" not in issue.message for issue in issues)

    audit_key = DEFAULT_METADATA_REGISTRY.get_key("audit.sink")
    registry_mismatch = MetadataRegistry(
        version="1.0",
        keys={"audit.sink": audit_key},
        profiles={"test": RegistryRequirements(name="test", required=("audit.sink",))},
        strict=False,
    )
    issues = validate_metadata(
        {"audit.sink": "openlineage"},
        registry=registry_mismatch,
        strict=True,
        scope="step",
        profile="test",
    )
    assert any("scope" in issue.message for issue in issues)
    assert all("missing required metadata key" not in issue.message for issue in issues)


def test_validate_metadata_checks_the_profile_on_empty_metadata() -> None:
    for metadata in ({}, None):
        issues = validate_metadata(metadata, scope="pipeline", profile="governance")
        assert sorted(issue.key for issue in issues) == ["audit.sink", "ownership.team"]
        assert {issue.level for issue in issues} == {LEVEL_WARNING}

    strict_issues = validate_metadata({}, scope="pipeline", profile="governance", strict=True)

    assert {issue.level for issue in strict_issues} == {LEVEL_ERROR}


def test_validate_metadata_counts_a_blank_required_value_missing() -> None:
    metadata = {"audit.sink": "  ", "ownership.team": " data-platform "}

    issues = validate_metadata(metadata, scope="pipeline", profile="governance")

    assert [issue.key for issue in issues] == ["audit.sink"]


def test_validate_metadata_reads_the_registry_strictness_default() -> None:
    strict_registry = attrs.evolve(DEFAULT_METADATA_REGISTRY, strict=True)

    declared = validate_metadata({"unknown.key": 1}, registry=strict_registry)
    overridden = validate_metadata({"unknown.key": 1}, registry=strict_registry, strict=False)

    assert [issue.level for issue in declared] == [LEVEL_ERROR]
    assert [issue.level for issue in overridden] == [LEVEL_WARNING]
