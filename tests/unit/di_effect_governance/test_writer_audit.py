"""Tests for the controlled writer recording each write decision in the audit log."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.principals import agent_principal
from di_effect_governance.policy.audit import AuditLog
from di_effect_governance.policy.gateway import AccessDeniedError
from di_effect_governance.policy.gateway import ControlledWriter

# ============================================================================
# Test Data
# ============================================================================

PURPOSE = "catalog_publication"
VERSION = "2026-12-30.2"
TARGET = "curated/bars/dt=2026-01-02/part.parquet"

# ============================================================================
# Private Helpers
# ============================================================================


def _writer(audit: AuditLog | None = None) -> ControlledWriter:
    return ControlledWriter(
        catalog="lake_core",
        prefix="curated/bars",
        service_account="service_account:lake-writer",
        purpose=PURPOSE,
        policy_version=VERSION,
        audit=audit,
    )


class _FailingSink:
    """An audit sink whose every write raises."""

    def record(self, event: object) -> None:
        raise OSError("disk full")


def _writer_principal() -> Principal:
    return Principal(kind="service_account", subject="service_account:lake-writer", team="platform")


# ============================================================================
# Tests
# ============================================================================


def test_an_admitted_write_is_recorded_with_its_declaration_and_target() -> None:
    log = AuditLog()
    writer = _writer(log)
    assert writer.admit_write(_writer_principal(), TARGET) == TARGET
    (record,) = log.find(team="platform", purpose=PURPOSE)
    assert record.decision == "allow"
    assert record.action == "write"
    assert record.resource_type == "catalog"
    assert record.subject == "service_account:lake-writer"
    assert record.team == "platform"
    assert record.actor is None
    assert record.auth_method == "oidc"
    assert record.purpose == PURPOSE
    assert record.policy_version == VERSION
    assert record.dataset_id == "lake_core"
    assert record.physical_binding == TARGET
    assert record.read_mode is None
    assert record.input_pins == ()
    assert record.reason_code is None
    assert log.find(read_mode="final") == ()
    assert log.find(policy_version=VERSION, purpose=PURPOSE) == (record,)


def test_a_refused_write_is_recorded_with_its_reason_code() -> None:
    log = AuditLog()
    writer = _writer(log)
    agent = agent_principal("agent:research", "person:alice", team="quant")
    with pytest.raises(AccessDeniedError, match="controlled writer"):
        writer.admit_write(agent, TARGET)
    with pytest.raises(AccessDeniedError, match="outside the prefix"):
        writer.admit_write(_writer_principal(), "raw/other/part.parquet")
    assert [(record.decision, record.reason_code) for record in log.records] == [
        ("deny", "not_writer_account"),
        ("deny", "outside_prefix"),
    ]
    assert [record.team for record in log.records] == ["quant", "platform"]
    assert all(record.policy_version == VERSION for record in log.records)
    assert all(record.read_mode is None for record in log.records)
    assert all(record.matched_rule_id is None for record in log.records)


def test_a_malformed_target_records_nothing_and_a_failed_log_write_refuses_the_write() -> None:
    log = AuditLog()
    writer = _writer(log)
    with pytest.raises(ValueError, match="target"):
        writer.admit_write(_writer_principal(), "curated/bars/../raw/part.parquet")
    with pytest.raises(ValueError, match="target"):
        writer.admit_write(_writer_principal(), "curated/bars//part.parquet")
    assert log.records == ()
    failing = _writer(_FailingSink())
    with pytest.raises(OSError, match="disk full"):
        failing.admit_write(_writer_principal(), TARGET)
