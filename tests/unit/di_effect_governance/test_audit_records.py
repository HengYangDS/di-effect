"""Tests for the closed audit record and its filters."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.policy.audit import AuditEvent
from di_effect_governance.policy.audit import PinRef
from di_effect_governance.policy.audit import build_audit_record
from di_effect_governance.policy.audit import find_audit_records


def _record(**overrides: object) -> AuditEvent:
    values: dict[str, object] = {
        "subject": "person:alice",
        "team": "quant",
        "actor": "agent:research",
        "purpose": "research",
        "policy_version": "2026-12-22.1",
        "read_mode": "pinned",
        "input_pins": (PinRef("lake_core", 42), PinRef("lake_restricted", 7)),
        "action": "read",
        "resource_type": "table",
        "decision": "allow",
        "dataset_id": "ds://lake/curated/bars",
        "physical_binding": "lake_core.curated.bars",
        "run_id": "run-1",
        "event_id": "evt-1",
        "occurred_at": "2026-12-22T10:00:00+00:00",
        "recorded_at": "2026-12-22T10:00:01+00:00",
    }
    values.update(overrides)
    return build_audit_record(**values)  # type: ignore[arg-type]


def test_an_audit_record_carries_identity_purpose_policy_version_read_mode_and_pins() -> None:
    record = _record()
    assert record.subject == "person:alice"
    assert record.team == "quant"
    assert record.actor == "agent:research"
    assert record.purpose == "research"
    assert record.policy_version == "2026-12-22.1"
    assert record.read_mode == "pinned"
    assert record.input_pins == (PinRef("lake_core", 42), PinRef("lake_restricted", 7))
    payload = record.to_payload()
    assert payload["subject"] == "person:alice"
    assert payload["team"] == "quant"
    assert payload["actor"] == "agent:research"
    assert payload["purpose"] == "research"
    assert payload["policy_version"] == "2026-12-22.1"
    assert payload["read_mode"] == "pinned"
    assert payload["input_pins"] == [
        {"catalog": "lake_core", "snapshot_id": 42},
        {"catalog": "lake_restricted", "snapshot_id": 7},
    ]
    assert "rows" not in payload
    assert "values" not in payload


def test_audit_filters_find_records_by_each_minimal_field_and_pin_vector() -> None:
    first = _record()
    second = _record(
        subject="person:bob",
        team="research",
        actor=None,
        purpose="trading",
        read_mode="final",
        input_pins=(PinRef("lake_core", 43),),
        event_id="evt-2",
    )
    records = (first, second)
    assert find_audit_records(records, subject="person:alice") == (first,)
    assert find_audit_records(records, team="research") == (second,)
    assert find_audit_records(records, team="quant", read_mode="pinned") == (first,)
    assert find_audit_records(records, actor="agent:research") == (first,)
    assert find_audit_records(records, purpose="trading") == (second,)
    assert find_audit_records(records, policy_version="2026-12-22.1") == records
    assert find_audit_records(records, read_mode="final") == (second,)
    pins = (PinRef("lake_restricted", 7), PinRef("lake_core", 42))
    assert find_audit_records(records, pins=pins) == (first,)
    assert find_audit_records(records, subject=" person:alice ", purpose=" research ") == (first,)
    assert find_audit_records(records, subject="person:alice", read_mode="final") == ()


def test_an_audit_record_refuses_invalid_values_and_has_no_open_payload() -> None:
    with pytest.raises(ValueError):
        _record(decision="maybe")
    with pytest.raises(ValueError):
        _record(read_mode="magic")
    with pytest.raises(ValueError):
        _record(purpose=" ")
    with pytest.raises(ValueError):
        PinRef("lake_core", -1)
    with pytest.raises(TypeError):
        PinRef("lake_core", True)
    names = {field.name for field in AuditEvent.__attrs_attrs__}
    assert "raw_values" not in names
    assert "rows" not in names
    with pytest.raises(TypeError):
        AuditEvent(unknown="value")  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="repeat"):
        _record(input_pins=(PinRef("lake_core", 42), PinRef("lake_core", 42)))
    with pytest.raises(ValueError):
        _record(actor=" ")
    with pytest.raises(ValueError):
        _record(auth_method="")


def test_a_read_mode_belongs_to_a_read_record() -> None:
    with pytest.raises(ValueError, match="read_mode"):
        _record(read_mode=None)
    with pytest.raises(ValueError):
        _record(read_mode="magic")
    write = _record(action="write", read_mode=None, dataset_id="lake_core")
    assert write.read_mode is None
    assert write.to_payload()["read_mode"] is None
    with pytest.raises(ValueError, match="read_mode"):
        _record(action="write", read_mode="final")
    with pytest.raises(ValueError):
        _record(action=None, read_mode=None)


def test_an_audit_record_carries_the_team() -> None:
    record = _record(team=" research ")
    assert record.team == "research"
    assert record.to_payload()["team"] == "research"
    assert find_audit_records((record,), team=" research ") == (record,)
    assert find_audit_records((record,), team="quant") == ()
    with pytest.raises(ValueError):
        _record(team=None)
    with pytest.raises(ValueError):
        _record(team=" ")
