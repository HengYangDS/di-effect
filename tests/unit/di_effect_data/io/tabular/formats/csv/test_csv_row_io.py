"""Tests for CSV row IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import csv
from pathlib import Path

import pytest

import di_effect_data.io.tabular.formats.csv.rows as csv_rows

# ============================================================================
# Tests
# ============================================================================


def test_write_and_read_csv_rows_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "data.csv"
    rows = [{"id": 1, "value": "2.5"}, {"id": 2, "value": "3"}]
    csv_rows.write_csv_rows(path, rows, params={"csv.quoting": "minimal"})
    loaded = csv_rows.read_csv_rows(path, infer_types=True, encoding="utf-8")
    assert loaded == [{"id": 1, "value": 2.5}, {"id": 2, "value": 3}]


def test_write_csv_rows_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "empty.csv"
    csv_rows.write_csv_rows(path, [], params=None)
    assert path.read_text(encoding="utf-8") == ""


def test_write_and_read_csv_payload_roundtrip() -> None:
    rows = [{"name": "alpha,beta", "value": "1"}]
    payload = csv_rows.write_csv_payload(
        rows,
        encoding="utf-8",
        params={"csv.quoting": "none", "csv.escapechar": "\\"},
    )
    restored = csv_rows.read_csv_payload(payload, infer_types=False, encoding="utf-8")
    assert restored == [{"name": "alpha,beta", "value": "1"}]


def test_csv_payload_preserves_fields_and_explicit_missing_values() -> None:
    rows = [{"id": 1, "name": "Café", "ignored": "unused"}, {"id": 2}]
    params = {
        "csv.fieldnames": ("name", "id"),
        "csv.delimiter": ";",
        "csv.lineterminator": "\r\n",
        "csv.extrasaction": "ignore",
        "csv.restval": "missing",
    }
    payload = csv_rows.write_csv_payload(iter(rows), encoding="utf-8", params=params)
    assert payload.decode() == "name;id\r\nCafé;1\r\nmissing;2\r\n"
    restored = csv_rows.read_csv_payload(
        payload,
        infer_types=True,
        encoding="utf-8",
        params={"csv.delimiter": ";"},
    )
    assert restored == [{"name": "Café", "id": 1}, {"name": "missing", "id": 2}]
    assert rows == [{"id": 1, "name": "Café", "ignored": "unused"}, {"id": 2}]
    assert params["csv.fieldnames"] == ("name", "id")


def test_empty_csv_payload_with_explicit_fields_retains_header() -> None:
    payload = csv_rows.write_csv_payload(
        [],
        encoding="utf-8",
        params={"csv.fieldnames": ["id", "name"]},
    )
    assert payload == b"id,name\n"
    assert csv_rows.read_csv_payload(payload, infer_types=True, encoding="utf-8") == []


def test_csv_payload_rejects_unconfigured_extra_fields() -> None:
    with pytest.raises(ValueError, match="fields not in fieldnames"):
        csv_rows.write_csv_payload(
            [{"id": 1, "extra": 2}],
            encoding="utf-8",
            params={"csv.fieldnames": ["id"]},
        )


def test_csv_payload_reads_headerless_records_with_explicit_fields() -> None:
    rows = csv_rows.read_csv_payload(
        b"1, 2.5\n2, text\n",
        infer_types=True,
        encoding="utf-8",
        params={"csv.fieldnames": ["id", "value"], "csv.skipinitialspace": True},
    )
    assert rows == [{"id": 1, "value": 2.5}, {"id": 2, "value": "text"}]


def test_csv_payload_inference_preserves_missing_extra_and_blank_cells() -> None:
    rows = csv_rows.read_csv_payload(
        b"id,value\n1\n2,  \n3,text,overflow\n",
        infer_types=True,
        encoding="utf-8",
    )
    assert rows == [
        {"id": 1, "value": None},
        {"id": 2, "value": "  "},
        {"id": 3, "value": "text", None: ["overflow"]},
    ]


@pytest.mark.parametrize("quoting", ["minimal", "all", "nonnumeric"])
def test_csv_payload_roundtrips_native_quoted_records(quoting: str) -> None:
    rows = [{"name": 'a,"b"\nsecond line', "value": 2.5}]
    params = {"csv.quoting": quoting}
    payload = csv_rows.write_csv_payload(rows, encoding="utf-8", params=params)
    restored = csv_rows.read_csv_payload(payload, infer_types=True, encoding="utf-8", params=params)
    assert restored == rows


def test_csv_payload_strict_reader_rejects_unclosed_quote() -> None:
    with pytest.raises(csv.Error, match="unexpected end of data"):
        csv_rows.read_csv_payload(
            b'name\n"unclosed\n',
            infer_types=False,
            encoding="utf-8",
            params={"csv.quoting": "minimal", "csv.strict": True},
        )
