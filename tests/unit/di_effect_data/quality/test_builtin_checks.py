"""Tests for di_effect_data.quality.builtin."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.quality.builtin import check_drift_ks
from di_effect_data.quality.builtin import check_drift_psi
from di_effect_data.quality.builtin import check_row_count
from di_effect_data.quality.builtin import check_schema_columns
from di_effect_data.quality.builtin import resolve_quality_checks
from di_effect_data.quality.definitions import run_quality_checks

# ============================================================================
# Fakes
# ============================================================================


class DummyColumns:
    def __init__(self, columns: object) -> None:
        self.columns = columns


class DummySchema:
    def __init__(self, names: object) -> None:
        self.names = names


class DummyWithSchema:
    def __init__(self, names: object) -> None:
        self.schema = DummySchema(names)


class DummyShape:
    def __init__(self, shape: object) -> None:
        self.shape = shape


class DummyNoLen:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_row_count_passes() -> None:
    check = check_row_count(min_rows=1, max_rows=3)
    report = check.evaluate([1, 2])
    assert report.ok


def test_row_count_fails() -> None:
    check = check_row_count(min_rows=2)
    report = check.evaluate([1])
    assert not report.ok
    assert "row_count" in report.issues[0].message
    report = check_row_count(min_rows=1, max_rows=1).evaluate([1, 2])
    assert not report.ok


def test_row_count_shape_and_invalid_params() -> None:
    report = check_row_count(min_rows=1).evaluate(DummyShape((3, 1)))
    assert report.ok
    with pytest.raises(ValueError):
        check_row_count(min_rows=-1)
    with pytest.raises(ValueError):
        check_row_count(min_rows=2, max_rows=1)


def test_row_count_type_error() -> None:
    report = check_row_count(min_rows=1).evaluate(DummyNoLen())
    assert not report.ok


def test_schema_columns_passes_for_mapping() -> None:
    check = check_schema_columns(["a", "b"])
    report = check.evaluate({"a": 1, "b": 2})
    assert report.ok


def test_schema_columns_fails_for_extra() -> None:
    check = check_schema_columns(["a"], allow_extra=False)
    report = check.evaluate(DummyColumns(["a", "b"]))
    assert not report.ok
    assert "extra" in report.issues[0].message


def test_schema_columns_missing_and_schema_attr() -> None:
    check = check_schema_columns(["a", "b"])
    report = check.evaluate(DummyColumns(["a"]))
    assert not report.ok
    assert "missing" in report.issues[0].message
    report = check.evaluate(DummyWithSchema(["a", "b"]))
    assert report.ok


def test_schema_columns_invalid_expected_and_type_error() -> None:
    with pytest.raises(ValueError):
        check_schema_columns([])
    report = check_schema_columns(["a"]).evaluate(DummyNoLen())
    assert not report.ok


def test_drift_psi_detects_change() -> None:
    check = check_drift_psi([0, 0, 0, 1, 1, 1], threshold=0.05, bins=3)
    report = check.evaluate([0, 0, 0, 0, 0, 0])
    assert not report.ok


def test_drift_ks_passes_for_similar() -> None:
    check = check_drift_ks([1, 2, 3, 4], threshold=0.6)
    report = check.evaluate([1, 2, 3, 4])
    assert report.ok


@pytest.mark.parametrize(
    ("reference", "current", "distance"),
    [
        ([1], [1], 0.0),
        ([1, 1, 2], [2, 1, 1], 0.0),
        ([1, 1, 2, 2], [1, 2], 0.0),
        ([1, 1, 2], [1, 2, 2], 1 / 3),
        ([0, 0], [1, 1], 1.0),
    ],
)
def test_drift_ks_compares_empirical_cdf_jumps(
    reference: list[float], current: list[float], distance: float
) -> None:
    assert check_drift_ks(reference, threshold=distance + 1e-9).evaluate(current).ok
    if distance:
        assert not check_drift_ks(reference, threshold=distance - 1e-9).evaluate(current).ok
        assert not check_drift_ks(current, threshold=distance - 1e-9).evaluate(reference).ok


def test_drift_psi_validation_and_constant() -> None:
    with pytest.raises(ValueError):
        check_drift_psi([1, 2], bins=1)
    with pytest.raises(ValueError):
        check_drift_psi([1, 2], threshold=0)
    with pytest.raises(ValueError):
        check_drift_psi([])
    with pytest.raises(ValueError):
        check_drift_psi(["bad"])
    check = check_drift_psi([1, 1], threshold=0.1, bins=2)
    report = check.evaluate([1, 1])
    assert report.ok


def test_drift_psi_mapping_and_non_numeric() -> None:
    check = check_drift_psi({"a": 1, "b": 2}, threshold=0.5, bins=2)
    report = check.evaluate({"x": 1, "y": 2})
    assert report.ok
    report = check.evaluate(["bad"])
    assert not report.ok


def test_drift_ks_validation_and_branches() -> None:
    with pytest.raises(ValueError):
        check_drift_ks([1], threshold=0)
    check = check_drift_ks([1], threshold=1.0)
    report = check.evaluate([1, 2])
    assert report.ok
    report = check.evaluate([1])
    assert report.ok
    report = check_drift_ks([1, 2], threshold=1.0).evaluate([1])
    assert report.ok
    report = check_drift_ks([1, 2], threshold=0.1).evaluate([10, 10])
    assert not report.ok
    report = check_drift_ks([1], threshold=1.0).evaluate([])
    assert not report.ok


def test_resolve_quality_checks() -> None:
    checks = resolve_quality_checks(["row_count"], params={"row_count": {"min_rows": 1}})
    assert len(checks) == 1
    with pytest.raises(ValueError):
        resolve_quality_checks(["schema"])
    with pytest.raises(ValueError):
        resolve_quality_checks(["unknown"])


def test_run_quality_checks_aggregates_builtins() -> None:
    checks = [
        check_row_count(min_rows=2),
        check_schema_columns(["a", "b"]),
    ]
    report = run_quality_checks({"a": 1}, checks)
    assert len(report.issues) == 2
