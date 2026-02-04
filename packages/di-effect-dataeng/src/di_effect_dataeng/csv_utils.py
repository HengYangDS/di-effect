"""CSV helpers for data platform IO."""

import csv
from io import StringIO
from pathlib import Path
from typing import Iterable
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple

__all__ = [
    'read_csv_rows',
    'read_csv_payload',
    'write_csv_rows',
    'write_csv_payload',
    'resolve_csv_reader_options',
    'resolve_csv_writer_options',
]

_CSV_QUOTING_MAP = {
    'none': csv.QUOTE_NONE,
    'minimal': csv.QUOTE_MINIMAL,
    'all': csv.QUOTE_ALL,
    'nonnumeric': csv.QUOTE_NONNUMERIC,
}


def _ensure_params(params: Optional[Mapping[str, object]]) -> MutableMapping[str, object]:
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError('csv params must be a mapping')
    return dict(params)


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


def _resolve_csv_bool(params: Mapping[str, object], key: str) -> Optional[bool]:
    if key not in params:
        return None
    value = params.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ('1', 'true', 'yes', 'on'):
            return True
        if normalized in ('0', 'false', 'no', 'off'):
            return False
    raise TypeError(f'{key} must be a boolean')


def _resolve_csv_char(params: Mapping[str, object], key: str) -> Optional[str]:
    if key not in params:
        return None
    value = params.get(key)
    if value is None:
        return None
    text = value if isinstance(value, str) else str(value)
    if len(text) != 1:
        raise ValueError(f'{key} must be a single character')
    return text


def _resolve_csv_quoting(value: object) -> int:
    if value is None:
        return csv.QUOTE_NONE
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        key = value.strip().lower()
        if key.startswith('quote_'):
            key = key[6:]
        if key in _CSV_QUOTING_MAP:
            return _CSV_QUOTING_MAP[key]
    raise ValueError('csv.quoting must be one of: none, minimal, all, nonnumeric')


def _resolve_csv_common_options(params: Mapping[str, object]) -> MutableMapping[str, object]:
    options: MutableMapping[str, object] = {}
    quoting = _resolve_csv_quoting(params.get('csv.quoting'))
    options['quoting'] = quoting

    escapechar = _resolve_csv_char(params, 'csv.escapechar')
    if quoting == csv.QUOTE_NONE and escapechar is None:
        escapechar = '\\'
    if escapechar is not None:
        options['escapechar'] = escapechar

    delimiter = _resolve_csv_char(params, 'csv.delimiter')
    if delimiter is not None:
        options['delimiter'] = delimiter

    quotechar = _resolve_csv_char(params, 'csv.quotechar')
    if quotechar is not None:
        options['quotechar'] = quotechar

    doublequote = _resolve_csv_bool(params, 'csv.doublequote')
    if doublequote is not None:
        options['doublequote'] = doublequote

    skipinitialspace = _resolve_csv_bool(params, 'csv.skipinitialspace')
    if skipinitialspace is not None:
        options['skipinitialspace'] = skipinitialspace

    return options


def resolve_csv_reader_options(params: Optional[Mapping[str, object]] = None) -> MutableMapping[str, object]:
    active_params = _ensure_params(params)
    options = _resolve_csv_common_options(active_params)
    strict = _resolve_csv_bool(active_params, 'csv.strict')
    if strict is not None:
        options['strict'] = strict
    fieldnames = active_params.get('csv.fieldnames')
    if fieldnames is not None:
        if not isinstance(fieldnames, (list, tuple)):
            raise TypeError('csv.fieldnames must be a list or tuple')
        options['fieldnames'] = list(fieldnames)
    return options


def resolve_csv_writer_options(
    params: Optional[Mapping[str, object]] = None,
) -> Tuple[MutableMapping[str, object], Optional[Sequence[object]]]:
    active_params = _ensure_params(params)
    options = _resolve_csv_common_options(active_params)
    lineterminator = active_params.get('csv.lineterminator')
    if lineterminator is not None:
        options['lineterminator'] = str(lineterminator)
    extrasaction = active_params.get('csv.extrasaction')
    if extrasaction is not None:
        normalized = str(extrasaction).strip().lower()
        if normalized not in ('raise', 'ignore'):
            raise ValueError('csv.extrasaction must be "raise" or "ignore"')
        options['extrasaction'] = normalized
    if 'csv.restval' in active_params:
        options['restval'] = active_params.get('csv.restval')
    fieldnames = active_params.get('csv.fieldnames')
    if fieldnames is None:
        return options, None
    if not isinstance(fieldnames, (list, tuple)):
        raise TypeError('csv.fieldnames must be a list or tuple')
    return options, list(fieldnames)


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
