"""Tests for di_effect_data.checkpoints.schema."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.checkpoints.schema import build_schema_checkpoint
from di_effect_data.checkpoints.schema import validate_schema_checkpoint

# ============================================================================
# Tests
# ============================================================================


def test_build_schema_checkpoint_from_mapping() -> None:
    checkpoint = build_schema_checkpoint(
        {"order_id": 1, "amount": 10.0}, name="orders", version="1"
    )
    assert checkpoint["name"] == "orders"
    assert checkpoint["version"] == "1"
    assert "order_id" in checkpoint["columns"]


def test_validate_schema_checkpoint() -> None:
    data = {"order_id": 1, "amount": 10.0}
    checkpoint = build_schema_checkpoint(data, name="orders", version="1")
    assert validate_schema_checkpoint(data, checkpoint) is True
    with pytest.raises(ValueError):
        validate_schema_checkpoint({"order_id": 1}, checkpoint)


def test_schema_checkpoint_columns_from_object() -> None:
    class _Frame:
        columns = ["a", "b"]

    checkpoint = build_schema_checkpoint(_Frame(), name="frame", version="1")
    assert checkpoint["columns"] == ("a", "b")


def test_schema_checkpoint_columns_from_schema() -> None:
    class _Schema:
        names = ["x", "y"]

    class _Table:
        schema = _Schema()

    checkpoint = build_schema_checkpoint(_Table(), name="table", version="1")
    assert checkpoint["columns"] == ("x", "y")


def test_schema_checkpoint_columns_invalid_input() -> None:
    with pytest.raises(TypeError):
        build_schema_checkpoint(object(), name="bad", version="1")


def test_validate_schema_checkpoint_errors() -> None:
    with pytest.raises(TypeError):
        validate_schema_checkpoint({}, "bad")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        validate_schema_checkpoint({}, {"columns": "bad"})


def test_validate_schema_checkpoint_allow_extra() -> None:
    data = {"order_id": 1, "amount": 10.0, "extra": 1}
    checkpoint = build_schema_checkpoint(
        {"order_id": 1, "amount": 10.0}, name="orders", version="1"
    )
    assert validate_schema_checkpoint(data, checkpoint, allow_extra=True) is True


def test_validate_schema_checkpoint_missing_and_extra() -> None:
    checkpoint = build_schema_checkpoint(
        {"order_id": 1, "amount": 10.0}, name="orders", version="1"
    )
    with pytest.raises(ValueError) as excinfo:
        validate_schema_checkpoint({"order_id": 1, "extra": 1}, checkpoint)
    message = str(excinfo.value)
    assert "missing=amount" in message
    assert "extra=extra" in message


def test_validate_schema_checkpoint_extra_only() -> None:
    checkpoint = build_schema_checkpoint({"order_id": 1}, name="orders", version="1")
    with pytest.raises(ValueError) as excinfo:
        validate_schema_checkpoint({"order_id": 1, "extra": 1}, checkpoint)
    assert "extra=extra" in str(excinfo.value)
