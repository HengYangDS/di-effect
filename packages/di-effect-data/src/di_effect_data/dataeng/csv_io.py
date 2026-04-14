"""CSV IO operations.

Responsibility: Read and write CSV payloads with consistent options.
Usage: Use for dataset CSV serialization in workflows and connectors.
Boundary: Does not manage storage locations.
"""

# ============================================================================
# Imports
# ============================================================================

import csv
from io import StringIO
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_data.csv_options import resolve_csv_reader_options
from di_effect_data.csv_options import resolve_csv_writer_options
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_csv_rows',
    'read_csv_payload',
    'write_csv_rows',
    'write_csv_payload',
]

# ============================================================================
# Public API
# ============================================================================


def read_csv_rows(
    path: Path,
    *,
    infer_types: bool,
    encoding: str,
    params: Optional[Mapping[str, object]] = None,
) -> list:
    """Read CSV rows from disk.

    Args:
        path (Path): CSV file path.
        infer_types (bool): Whether to coerce scalar types.
        encoding (str): Text encoding to use.
        params (Optional[Mapping[str, object]]): Optional CSV parameter overrides.

    Returns:
        list: List of row mappings.
    """
    rows = []
    options = resolve_csv_reader_options(params)
    options_any = cast(Dict[str, Any], options)
    with open_text(path, encoding=encoding, newline='') as handle:
        reader = csv.DictReader(handle, **options_any)
        for row in reader:
            if infer_types:
                rows.append({key: _infer_scalar(value) for key, value in row.items()})
            else:
                rows.append(dict(row))
    return rows


def write_csv_rows(
    path: Path,
    rows: Iterable[Mapping[str, object]],
    *,
    encoding: str = 'utf-8',
    params: Optional[Mapping[str, object]] = None,
) -> None:
    """Write CSV rows to disk.

    Args:
        path (Path): CSV file path.
        rows (Iterable[Mapping[str, object]]): Row mappings to write.
        encoding (str): Text encoding to use.
        params (Optional[Mapping[str, object]]): Optional CSV parameter overrides.
    """
    row_list = list(rows)
    options, fieldnames = resolve_csv_writer_options(params)
    if not row_list and not fieldnames:
        write_text(path, '', encoding=encoding)
        return
    if fieldnames is None:
        fieldnames = list(row_list[0].keys()) if row_list else []
    with open_text(path, mode='w', encoding=encoding, newline='') as handle:
        options_any = cast(Dict[str, Any], options)
        writer = csv.DictWriter(handle, fieldnames=fieldnames, **options_any)
        writer.writeheader()
        if row_list:
            writer.writerows(row_list)


def read_csv_payload(
    payload: bytes,
    *,
    infer_types: bool,
    encoding: str,
    params: Optional[Mapping[str, object]] = None,
) -> list:
    """Read CSV rows from a bytes payload.

    Args:
        payload (bytes): CSV content as bytes.
        infer_types (bool): Whether to coerce scalar types.
        encoding (str): Text encoding to use.
        params (Optional[Mapping[str, object]]): Optional CSV parameter overrides.

    Returns:
        list: List of row mappings.
    """
    options = resolve_csv_reader_options(params)
    options_any = cast(Dict[str, Any], options)
    text = payload.decode(encoding)
    reader = csv.DictReader(StringIO(text), **options_any)
    rows = []
    for row in reader:
        if infer_types:
            rows.append({key: _infer_scalar(value) for key, value in row.items()})
        else:
            rows.append(dict(row))
    return rows


def write_csv_payload(
    rows: Iterable[Mapping[str, object]],
    *,
    encoding: str,
    params: Optional[Mapping[str, object]] = None,
) -> bytes:
    """Write CSV rows to a bytes payload.

    Args:
        rows (Iterable[Mapping[str, object]]): Row mappings to write.
        encoding (str): Text encoding to use.
        params (Optional[Mapping[str, object]]): Optional CSV parameter overrides.

    Returns:
        bytes: CSV bytes payload.
    """
    row_list = list(rows)
    options, fieldnames = resolve_csv_writer_options(params)
    if not row_list and not fieldnames:
        return b''
    if fieldnames is None:
        fieldnames = list(row_list[0].keys()) if row_list else []
    output = StringIO()
    options_any = cast(Dict[str, Any], options)
    writer = csv.DictWriter(output, fieldnames=fieldnames, **options_any)
    writer.writeheader()
    if row_list:
        writer.writerows(row_list)
    return output.getvalue().encode(encoding)


# ============================================================================
# Private Helpers
# ============================================================================


def _infer_scalar(value: object) -> object:
    """Infer scalar.

    Args:
        value (object): Input value.

    Returns:
        object: Computed result.
    """
    if value is None or not isinstance(value, str):
        return value
    text = value.strip()
    if text == '':
        return value
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return value
