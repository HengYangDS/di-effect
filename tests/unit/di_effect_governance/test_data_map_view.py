"""Tests for di_effect_governance.lineage.data_map."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.lineage.data_map import build_data_map_access_event
from di_effect_governance.lineage.data_map import build_data_map_view
from di_effect_governance.policy.access import AccessPolicy
from di_effect_governance.policy.access import AccessRule
from di_effect_governance.policy.access_decision import AccessDecision

# ============================================================================
# Private Helpers
# ============================================================================


def _snapshot() -> object:
    """Return snapshot."""
    return {
        "snapshot_time": "2026-01-01T00:00:00",
        "release_version": "1.0.0",
        "datasets": [
            {
                "id": "ds://raw/orders",
                "owner": "team-data",
                "tier": "gold",
                "region": "cn-hk",
                "schema": {"name": "orders", "version": "1"},
                "inputs": [],
                "outputs": ["ds://curated/orders"],
                "classification": "pii",
                "quality.pass": True,
            },
            {
                "id": "ds://curated/orders",
                "owner": "team-data",
                "tier": "gold",
                "region": "cn-hk",
                "schema": {"name": "orders", "version": "2"},
                "inputs": ["ds://raw/orders"],
                "outputs": [],
            },
        ],
        "lineage": [
            {
                "from": "ds://raw/orders",
                "to": "ds://curated/orders",
                "pipeline": "orders_pipeline",
                "step": "transform",
            }
        ],
    }


def _snapshot_with_audit() -> object:
    """Return snapshot with audit."""
    snapshot = _snapshot()
    snapshot["datasets"] = list(snapshot["datasets"])
    snapshot["datasets"].append(
        {
            "id": "ds://audit/logs",
            "owner": "team-audit",
            "tier": "silver",
            "region": "cn-hk",
            "schema": {"name": "audit", "version": "1"},
            "inputs": [],
            "outputs": [],
            "classification": "internal",
            "audit.note": "checked",
            "ownership.team": "ops",
            "quality.score": 0.9,
        }
    )
    return snapshot


# ============================================================================
# Tests
# ============================================================================


def test_build_data_map_view_viewer_filters_fields() -> None:
    result = build_data_map_view(_snapshot(), role="viewer")
    view = result.view
    assert "release_version" not in view
    assert view["snapshot_time"] == "2026-01-01T00:00:00"
    datasets = {item["id"]: item for item in view["datasets"]}
    raw = datasets["ds://raw/orders"]
    assert "classification" not in raw
    assert "quality.pass" not in raw
    assert raw["owner"] == "team-data"
    assert raw["region"] == "cn-hk"
    assert view["lineage"][0]["from"] == "ds://raw/orders"


def test_build_data_map_view_owner_includes_release_and_quality() -> None:
    result = build_data_map_view(_snapshot(), role="owner")
    view = result.view
    assert view["release_version"] == "1.0.0"
    datasets = {item["id"]: item for item in view["datasets"]}
    raw = datasets["ds://raw/orders"]
    assert raw["classification"] == "pii"
    assert raw["quality.pass"] is True


def test_build_data_map_view_auditor_includes_audit_fields() -> None:
    result = build_data_map_view(_snapshot_with_audit(), role="auditor")
    view = result.view
    assert view["release_version"] == "1.0.0"
    audit = {item["id"]: item for item in view["datasets"]}["ds://audit/logs"]
    assert audit["classification"] == "internal"
    assert audit["audit.note"] == "checked"
    assert audit["ownership.team"] == "ops"
    assert "quality.score" not in audit


def test_build_data_map_view_access_policy_filters() -> None:
    policy = AccessPolicy(
        deny=(AccessRule(False, roles=("viewer",), classifications=("pii",)),), default_allow=True
    )
    result = build_data_map_view(_snapshot(), role="viewer", access_policy=policy)
    ids = {item["id"] for item in result.view["datasets"]}
    assert "ds://raw/orders" not in ids
    assert "ds://curated/orders" in ids


def test_build_data_map_view_respects_region() -> None:
    policy = AccessPolicy(
        allow=(AccessRule(True, roles=("viewer",), regions=("us",)),), default_allow=False
    )
    result = build_data_map_view(_snapshot(), role="viewer", access_policy=policy)
    assert result.view["datasets"] == []


def test_build_data_map_view_redaction() -> None:
    result = build_data_map_view(_snapshot(), role="viewer", redaction_keys="owner")
    raw = result.view["datasets"][0]
    assert raw["owner"] == "***"


def test_build_data_map_view_invalid_role() -> None:
    with pytest.raises(ValueError):
        build_data_map_view(_snapshot(), role="bad")


def test_build_data_map_view_emits_events() -> None:
    policy = AccessPolicy(deny=(AccessRule(False, roles=("viewer",), classifications=("pii",)),))
    result = build_data_map_view(
        _snapshot(), role="viewer", actor="user-1", access_policy=policy, env="prod"
    )
    assert len(result.events) == 2
    denied = next(event for event in result.events if event["asset"] == "ds://raw/orders")
    assert denied["metadata"]["decision"] == "deny"


def test_build_data_map_view_event_reason_and_env() -> None:
    policy = AccessPolicy(
        deny=(AccessRule(False, roles=("viewer",), classifications=("pii",), reason="nope"),)
    )
    result = build_data_map_view(
        _snapshot(), role="viewer", actor="user-1", access_policy=policy, env="prod"
    )
    denied = next(event for event in result.events if event["asset"] == "ds://raw/orders")
    assert denied["metadata"]["reason"] == "nope"
    assert denied["metadata"]["env"] == "prod"


def test_build_data_map_view_include_denied_and_lineage() -> None:
    policy = AccessPolicy(deny=(AccessRule(False, roles=("viewer",), classifications=("pii",)),))
    result = build_data_map_view(
        _snapshot(), role="viewer", access_policy=policy, include_denied=True
    )
    ids = {item["id"] for item in result.view["datasets"]}
    assert "ds://raw/orders" in ids
    assert result.view["lineage"]


def test_build_data_map_view_handles_invalid_entries() -> None:
    snapshot = _snapshot()
    snapshot["datasets"] = ["bad", {"id": None, "owner": "team"}]
    snapshot["lineage"] = ["bad", {"from": "x"}]
    result = build_data_map_view(snapshot, role="viewer")
    assert result.view["datasets"]
    assert result.view["lineage"] == []


def test_build_data_map_view_without_snapshot_time() -> None:
    snapshot = _snapshot()
    snapshot.pop("snapshot_time", None)
    result = build_data_map_view(snapshot, role="viewer")
    assert "snapshot_time" not in result.view


def test_build_data_map_access_event_without_reason_or_env() -> None:
    event = build_data_map_access_event(
        actor="user-1",
        dataset_id="ds://raw/orders",
        role="viewer",
        decision=AccessDecision(True),
    )
    assert event["metadata"]["decision"] == "allow"
    assert "reason" not in event["metadata"]
    assert "env" not in event["metadata"]
