"""Tests for CSV option normalization."""

# ============================================================================
# Imports
# ============================================================================

import csv
from typing import TYPE_CHECKING
from typing import cast

import pytest

import di_effect_data.io.tabular.formats.csv.options as csv_options

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Tests
# ============================================================================


def test_csv_option_resolution_defaults_escape() -> None:
    options = csv_options.resolve_csv_options()
    assert options == csv_options.CSVOptions(escapechar="\\")
    assert csv_options.csv_quoting_value(options.quoting) == csv.QUOTE_NONE


@pytest.mark.parametrize("value", ["invalid", 9, object()])
def test_csv_option_resolution_rejects_unknown_quoting(value: object) -> None:
    with pytest.raises(ValueError, match="csv.quoting"):
        csv_options.resolve_csv_options({"csv.quoting": value})


@pytest.mark.parametrize("quoting", ["none", "minimal", "all", "nonnumeric"])
def test_csv_option_resolution_normalizes_quoting_names(quoting: str) -> None:
    options = csv_options.resolve_csv_options({"csv.quoting": f" QUOTE_{quoting.upper()} "})
    assert options.quoting == quoting


@pytest.mark.parametrize(
    ("value", "name"),
    [
        (csv.QUOTE_NONE, "none"),
        (csv.QUOTE_MINIMAL, "minimal"),
        (csv.QUOTE_ALL, "all"),
        (csv.QUOTE_NONNUMERIC, "nonnumeric"),
    ],
)
def test_csv_option_resolution_normalizes_native_quoting(value: int, name: str) -> None:
    options = csv_options.resolve_csv_options({"csv.quoting": value})
    assert options.quoting == name
    assert csv_options.csv_quoting_value(name) == value


def test_csv_quoting_value_rejects_unknown_name() -> None:
    with pytest.raises(ValueError, match="csv.quoting"):
        csv_options.csv_quoting_value("invalid")


@pytest.mark.parametrize("key", ["doublequote", "skipinitialspace", "strict"])
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, True),
        (False, False),
        (" 1 ", True),
        ("TRUE", True),
        ("yes", True),
        ("on", True),
        ("0", False),
        (" false ", False),
        ("NO", False),
        ("off", False),
    ],
)
def test_csv_option_resolution_normalizes_booleans(
    key: str,
    value: object,
    expected: bool,
) -> None:
    options = csv_options.resolve_csv_options({f"csv.{key}": value})
    assert getattr(options, key) is expected


@pytest.mark.parametrize("value", ["maybe", 1, None])
def test_csv_option_resolution_rejects_invalid_boolean(value: object) -> None:
    with pytest.raises(TypeError, match="csv.strict must be a boolean"):
        csv_options.resolve_csv_options({"csv.strict": value})


@pytest.mark.parametrize("key", ["delimiter", "quotechar", "escapechar"])
def test_csv_option_resolution_rejects_multiple_character_delimiters(key: str) -> None:
    with pytest.raises(ValueError, match=f"csv.{key} must be a single character"):
        csv_options.resolve_csv_options({f"csv.{key}": "too long"})


def test_csv_option_resolution_normalizes_explicit_defaults() -> None:
    options = csv_options.resolve_csv_options(
        {
            "csv.delimiter": None,
            "csv.quotechar": None,
            "csv.escapechar": None,
            "csv.fieldnames": None,
            "csv.extrasaction": None,
            "csv.lineterminator": None,
        }
    )
    assert options == csv_options.CSVOptions(escapechar="\\")


@pytest.mark.parametrize("fieldnames", [["a", "b"], ("a", "b"), []])
def test_csv_option_resolution_snapshots_fieldnames(
    fieldnames: list[str] | tuple[str, ...],
) -> None:
    options = csv_options.resolve_csv_options({"csv.fieldnames": fieldnames})
    assert options.fieldnames == list(fieldnames)
    assert options.fieldnames is not fieldnames


@pytest.mark.parametrize("fieldnames", ["bad", ["a", 1]])
def test_csv_option_resolution_rejects_invalid_fieldnames(fieldnames: object) -> None:
    with pytest.raises(TypeError, match="csv.fieldnames"):
        csv_options.resolve_csv_options({"csv.fieldnames": fieldnames})


def test_csv_option_resolution_normalizes_explicit_raise() -> None:
    options = csv_options.resolve_csv_options({"csv.extrasaction": " RAISE "})
    assert options.extrasaction == "raise"


def test_csv_option_resolution_rejects_invalid_extrasaction() -> None:
    with pytest.raises(ValueError, match="csv.extrasaction"):
        csv_options.resolve_csv_options({"csv.extrasaction": "bad"})


def test_csv_option_resolution_rejects_non_mapping() -> None:
    with pytest.raises(TypeError, match="csv params must be a mapping"):
        csv_options.resolve_csv_options(cast("Mapping[str, object]", []))


def test_csv_option_resolution_preserves_caller_parameters() -> None:
    params = {
        "csv.delimiter": ";",
        "csv.quotechar": "'",
        "csv.quoting": "minimal",
        "csv.escapechar": "\\",
        "csv.doublequote": False,
        "csv.skipinitialspace": True,
        "csv.lineterminator": "\n",
        "csv.fieldnames": ["id", "name"],
        "csv.extrasaction": " IGNORE ",
        "csv.restval": None,
    }
    original = dict(params)
    options = csv_options.resolve_csv_options(params)
    assert options == csv_options.CSVOptions(
        delimiter=";",
        quotechar="'",
        quoting="minimal",
        escapechar="\\",
        doublequote=False,
        skipinitialspace=True,
        fieldnames=["id", "name"],
        extrasaction="ignore",
        restval=None,
    )
    assert params == original


def test_csv_option_resolution_keeps_optional_escape_absent_when_quoting() -> None:
    options = csv_options.resolve_csv_options({"csv.quoting": "all", "csv.lineterminator": 7})
    assert options.escapechar is None
    assert options.lineterminator == "7"
