"""Tests for di_effect_governance.policy.redaction."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.policy.redaction import normalize_redact_keys
from di_effect_governance.policy.redaction import redact_from_metadata
from di_effect_governance.policy.redaction import redact_record

# ============================================================================
# Tests
# ============================================================================


def test_normalize_redact_keys() -> None:
    assert normalize_redact_keys(None) == ()
    assert normalize_redact_keys("a,b") == ("a", "b")
    assert normalize_redact_keys(["x", "y"]) == ("x", "y")


def test_redact_record_and_metadata() -> None:
    record = {"name": "alice", "ssn": "123", "age": 30}
    redacted = redact_record(record, keys=("ssn",))
    assert redacted["ssn"] == "***"
    assert redacted["name"] == "alice"

    redacted = redact_from_metadata([record], {"governance.redact_keys": ["ssn"]})
    assert redacted[0]["ssn"] == "***"


def test_redaction_errors_and_no_keys() -> None:
    with pytest.raises(TypeError):
        normalize_redact_keys(123)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        redact_record("bad", keys=("x",))  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        redact_from_metadata([{"x": 1}], "bad")  # type: ignore[arg-type]

    record = {"name": "bob"}
    redacted = redact_from_metadata([record], {"governance.redact_keys": ""})
    assert redacted[0] == record

    redacted_record = redact_record(record, keys=())
    assert redacted_record == record
