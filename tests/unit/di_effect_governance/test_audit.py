"""Tests for di_effect_governance.policy.audit."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.policy.audit import build_audit_event

# ============================================================================
# Tests
# ============================================================================


def test_build_audit_event() -> None:
    asset = DataAssetRef(name="orders", version="1")
    payload = build_audit_event("publish", actor="user-1", asset=asset, run_id="run-1")
    assert payload["action"] == "publish"
    assert payload["actor"] == "user-1"
    assert payload["asset"] == "orders:1"
    assert payload["run_id"] == "run-1"
    assert "timestamp" in payload


def test_build_audit_event_with_metadata_and_timestamp() -> None:
    payload = build_audit_event(
        "read",
        actor="user-2",
        asset="orders:2",
        metadata={"env": "test"},
        timestamp="2026-01-01T00:00:00",
    )
    assert payload["asset"] == "orders:2"
    assert payload["metadata"]["env"] == "test"
    assert payload["timestamp"] == "2026-01-01T00:00:00"


def test_build_audit_event_includes_ir_envelope() -> None:
    ir_payload = {"pipeline.ir.hash": "sha256:abc"}
    payload = build_audit_event(
        "publish",
        actor="user-3",
        asset="orders:3",
        ir=ir_payload,
    )
    assert payload["ir"] == ir_payload
