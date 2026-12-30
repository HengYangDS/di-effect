"""CSV IO operations for the canonical data package.

Responsibility: Read and write CSV payloads with consistent options.
Usage: Use for dataset CSV serialization in workflows, examples, and connectors.
Boundary: Does not manage storage locations.
"""

# ============================================================================
# Imports
# ============================================================================

import csv
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from contextlib import suppress
from io import StringIO
from pathlib import Path

import di_effect_data.io.tabular.formats.csv.options as csv_options
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Public API
# ============================================================================


def read_csv_rows(
    path: Path,
    *,
    infer_types: bool,
    encoding: str,
    params: Mapping[str, object] | None = None,
) -> list:
    """Read CSV rows from disk."""
    with open_text(path, encoding=encoding, newline="") as handle:
        return _read_csv_handle(handle, infer_types=infer_types, params=params)


def write_csv_rows(
    path: Path,
    rows: Iterable[Mapping[str, object]],
    *,
    encoding: str = "utf-8",
    params: Mapping[str, object] | None = None,
) -> None:
    """Write CSV rows to disk."""
    write_text(path, _render_csv_rows(rows, params=params), encoding=encoding, newline="")


def read_csv_payload(
    payload: bytes,
    *,
    infer_types: bool,
    encoding: str,
    params: Mapping[str, object] | None = None,
) -> list:
    """Read CSV rows from a bytes payload."""
    return _read_csv_handle(
        StringIO(payload.decode(encoding)), infer_types=infer_types, params=params
    )


def write_csv_payload(
    rows: Iterable[Mapping[str, object]],
    *,
    encoding: str,
    params: Mapping[str, object] | None = None,
) -> bytes:
    """Write CSV rows to a bytes payload."""
    return _render_csv_rows(rows, params=params).encode(encoding)


# ============================================================================
# Private Helpers
# ============================================================================


def _infer_scalar(value: object) -> object:
    """Infer scalar."""
    if value is None or not isinstance(value, str):
        return value
    text = value.strip()
    if text == "":
        return value
    digits = text.lstrip("+-")
    if "_" in text or (len(digits) > 1 and digits.startswith("0") and digits[1].isdigit()):
        return value
    with suppress(ValueError):
        return int(text)
    with suppress(ValueError):
        return float(text)
    return value


def _render_csv_rows(
    rows: Iterable[Mapping[str, object]],
    *,
    params: Mapping[str, object] | None = None,
) -> str:
    """Render rows into CSV text with canonical writer options."""
    row_list = list(rows)
    options = csv_options.resolve_csv_options(params)
    fieldnames = _writer_fieldnames(row_list, options.fieldnames)
    if not row_list and not fieldnames:
        return ""
    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
        delimiter=options.delimiter,
        quotechar=options.quotechar,
        escapechar=options.escapechar,
        quoting=csv_options.csv_quoting_value(options.quoting),
        doublequote=options.doublequote,
        skipinitialspace=options.skipinitialspace,
        lineterminator=options.lineterminator,
        extrasaction=options.extrasaction or "raise",
        restval=options.restval,
    )
    writer.writeheader()
    if row_list:
        writer.writerows(row_list)
    return output.getvalue()


def _read_csv_handle(
    handle: Iterable[str],
    *,
    infer_types: bool,
    params: Mapping[str, object] | None = None,
) -> list:
    """Read CSV rows from one text handle."""
    rows = []
    options = csv_options.resolve_csv_options(params)
    reader = csv.DictReader(
        handle,
        fieldnames=list(options.fieldnames) if options.fieldnames is not None else None,
        delimiter=options.delimiter,
        quotechar=options.quotechar,
        escapechar=options.escapechar,
        quoting=csv_options.csv_quoting_value(options.quoting),
        doublequote=options.doublequote,
        skipinitialspace=options.skipinitialspace,
        strict=options.strict,
    )
    for row in reader:
        if infer_types:
            rows.append({key: _infer_scalar(value) for key, value in row.items()})
        else:
            rows.append(dict(row))
    return rows


def _writer_fieldnames(
    rows: Sequence[Mapping[str, object]],
    configured: Sequence[str] | None,
) -> Sequence[str]:
    """Return field names for CSV writer construction."""
    if configured is not None:
        return list(configured)
    if not rows:
        return []
    return list(rows[0].keys())
