"""CSV helpers for data platform IO."""

import csv
from io import StringIO
from pathlib import Path
from typing import Iterable
from typing import Mapping
from typing import Optional

from di_effect_data.csv_options import resolve_csv_reader_options
from di_effect_data.csv_options import resolve_csv_writer_options

__all__ = [
    'read_csv_rows',
    'read_csv_payload',
    'write_csv_rows',
    'write_csv_payload',
]


def _infer_scalar(value: object) -> object:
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




def read_csv_rows(
    path: Path,
    *,
    infer_types: bool,
    encoding: str,
    params: Optional[Mapping[str, object]] = None,
) -> list:
    rows = []
    options = resolve_csv_reader_options(params)
    with path.open('r', encoding=encoding, newline='') as handle:
        reader = csv.DictReader(handle, **options)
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
    row_list = list(rows)
    options, fieldnames = resolve_csv_writer_options(params)
    if not row_list and not fieldnames:
        path.write_text('', encoding=encoding)
        return
    if fieldnames is None:
        fieldnames = list(row_list[0].keys()) if row_list else []
    with path.open('w', encoding=encoding, newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, **options)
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
    options = resolve_csv_reader_options(params)
    text = payload.decode(encoding)
    reader = csv.DictReader(StringIO(text), **options)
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
    row_list = list(rows)
    options, fieldnames = resolve_csv_writer_options(params)
    if not row_list and not fieldnames:
        return b''
    if fieldnames is None:
        fieldnames = list(row_list[0].keys()) if row_list else []
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames, **options)
    writer.writeheader()
    if row_list:
        writer.writerows(row_list)
    return output.getvalue().encode(encoding)
