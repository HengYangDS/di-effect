"""CSV option normalization for IO connectors.

Responsibility: Normalize canonical CSV options and project them into engine-specific keyword arguments.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import csv
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from typing_extensions import Literal

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.chars import normalize_optional_char

# ============================================================================
# Types and Constants
# ============================================================================

_CSVExtrasAction = Literal['raise', 'ignore']
_CSVQuotingValue = Literal[0, 1, 2, 3]
_CSV_QUOTING_FROM_STR: Mapping[str, _CSVQuotingValue] = {
    'none': 3,
    'minimal': 0,
    'all': 1,
    'nonnumeric': 2,
}
_CSV_QUOTING_TO_STR: Mapping[int, str] = {
    csv.QUOTE_NONE: 'none',
    csv.QUOTE_MINIMAL: 'minimal',
    csv.QUOTE_ALL: 'all',
    csv.QUOTE_NONNUMERIC: 'nonnumeric',
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class CSVOptions:
    """Normalized CSV options shared across IO engines."""

    delimiter: str = ','
    quotechar: str = '"'
    escapechar: Optional[str] = None
    quoting: str = 'none'
    doublequote: bool = True
    skipinitialspace: bool = False
    lineterminator: str = '\n'
    strict: bool = False
    fieldnames: Optional[Sequence[str]] = None
    extrasaction: Optional[_CSVExtrasAction] = 'raise'
    restval: Optional[object] = ''


def resolve_csv_options(params: Optional[Mapping[str, object]] = None) -> CSVOptions:
    """Normalize generic CSV options from parameter mapping."""
    active = _ensure_params(params)
    quoting = _resolve_csv_quoting(active.get('csv.quoting'))
    escapechar = _resolve_csv_optional_char(active, 'csv.escapechar')
    if quoting == 'none' and escapechar is None:
        escapechar = '\\'

    delimiter = _resolve_csv_char(active, 'csv.delimiter', ',')
    quotechar = _resolve_csv_char(active, 'csv.quotechar', '"')
    doublequote = _resolve_csv_bool(active, 'csv.doublequote', True)
    skipinitialspace = _resolve_csv_bool(active, 'csv.skipinitialspace', False)
    strict = _resolve_csv_bool(active, 'csv.strict', False)
    lineterminator = active.get('csv.lineterminator')
    lineterminator = '\n' if lineterminator is None else str(lineterminator)

    fieldnames = _resolve_csv_fieldnames(active.get('csv.fieldnames'))

    extrasaction = _resolve_csv_extrasaction(active.get('csv.extrasaction'))

    restval = active.get('csv.restval', '')

    return CSVOptions(
        delimiter=delimiter,
        quotechar=quotechar,
        escapechar=escapechar,
        quoting=quoting,
        doublequote=doublequote,
        skipinitialspace=skipinitialspace,
        lineterminator=lineterminator,
        strict=strict,
        fieldnames=fieldnames,
        extrasaction=extrasaction,
        restval=restval,
    )


def resolve_csv_reader_options(
    params: Optional[Mapping[str, object]] = None,
) -> MutableMapping[str, object]:
    """Resolve stdlib CSV reader options from parameters."""
    options = resolve_csv_options(params)
    resolved = _resolve_common_stdlib_options(options)
    resolved['strict'] = options.strict
    if options.fieldnames is not None:
        resolved['fieldnames'] = list(options.fieldnames)
    return resolved


def resolve_csv_writer_options(
    params: Optional[Mapping[str, object]] = None,
) -> Tuple[MutableMapping[str, object], Optional[Sequence[str]]]:
    """Resolve stdlib CSV writer options and fieldnames."""
    options = resolve_csv_options(params)
    resolved = _resolve_common_stdlib_options(options)
    resolved['lineterminator'] = options.lineterminator
    if options.extrasaction is not None:
        resolved['extrasaction'] = options.extrasaction
    if options.restval is not None:
        resolved['restval'] = options.restval
    return resolved, options.fieldnames


def resolve_csv_pandas_options(
    params: Optional[Mapping[str, object]] = None,
) -> MutableMapping[str, object]:
    """Resolve pandas CSV options from parameters."""
    options = resolve_csv_options(params)
    resolved: MutableMapping[str, object] = {
        'sep': options.delimiter,
        'quotechar': options.quotechar,
        'quoting': _quoting_to_csv(options.quoting),
        'doublequote': options.doublequote,
        'skipinitialspace': options.skipinitialspace,
        'lineterminator': options.lineterminator,
    }
    if options.escapechar is not None:
        resolved['escapechar'] = options.escapechar
    return resolved


def resolve_csv_polars_options(
    params: Optional[Mapping[str, object]] = None,
) -> MutableMapping[str, object]:
    """Resolve Polars CSV options from parameters."""
    options = resolve_csv_options(params)
    resolved: MutableMapping[str, object] = {
        'separator': options.delimiter,
        'quote_char': options.quotechar,
        'quoting': _quoting_to_csv(options.quoting),
        'double_quote': options.doublequote,
        'line_terminator': options.lineterminator,
    }
    if options.escapechar is not None:
        resolved['escape_char'] = options.escapechar
    return resolved


def csv_quoting_value(quoting: str) -> _CSVQuotingValue:
    """Return the stdlib CSV quoting constant for one normalized quoting name."""
    return _quoting_to_csv(quoting)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_params(params: Optional[Mapping[str, object]]) -> MutableMapping[str, object]:
    """Ensure params."""
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError('csv params must be a mapping')
    return dict(params)


def _resolve_csv_bool(params: Mapping[str, object], key: str, default: bool) -> bool:
    """Resolve a boolean CSV option."""
    if key not in params:
        return default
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


def _resolve_csv_char(params: Mapping[str, object], key: str, default: str) -> str:
    """Resolve a required single-character CSV option."""
    if key in params:
        value = normalize_optional_char(params.get(key), field=key)
        return value if value is not None else default
    return default


def _resolve_csv_optional_char(params: Mapping[str, object], key: str) -> Optional[str]:
    """Resolve an optional single-character CSV option."""
    if key not in params:
        return None
    return normalize_optional_char(params.get(key), field=key)


def _resolve_csv_fieldnames(value: object) -> Optional[Sequence[str]]:
    """Resolve optional CSV field names."""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)):
        raise TypeError('csv.fieldnames must be a list or tuple')
    fieldnames = []
    for item in value:
        if not isinstance(item, str):
            raise TypeError('csv.fieldnames entries must be strings')
        fieldnames.append(item)
    return fieldnames


def _resolve_csv_extrasaction(value: object) -> _CSVExtrasAction:
    """Resolve the DictWriter extrasaction option."""
    if value is None:
        return 'raise'
    normalized = str(value).strip().lower()
    if normalized == 'raise':
        return 'raise'
    if normalized == 'ignore':
        return 'ignore'
    raise ValueError('csv.extrasaction must be "raise" or "ignore"')


def _resolve_csv_quoting(value: object) -> str:
    """Resolve CSV quoting mode."""
    if value is None:
        return 'none'
    if isinstance(value, int):
        if value in _CSV_QUOTING_TO_STR:
            return _CSV_QUOTING_TO_STR[value]
        raise ValueError('csv.quoting must be one of: none, minimal, all, nonnumeric')
    if isinstance(value, str):
        key = value.strip().lower()
        if key.startswith('quote_'):
            key = key[6:]
        if key in _CSV_QUOTING_FROM_STR:
            return key
    raise ValueError('csv.quoting must be one of: none, minimal, all, nonnumeric')


def _quoting_to_csv(quoting: str) -> _CSVQuotingValue:
    """Return stdlib CSV quoting constant."""
    if quoting in _CSV_QUOTING_FROM_STR:
        return _CSV_QUOTING_FROM_STR[quoting]
    raise ValueError('csv.quoting must be one of: none, minimal, all, nonnumeric')


def _resolve_common_stdlib_options(options: CSVOptions) -> MutableMapping[str, object]:
    """Resolve common stdlib options."""
    resolved: MutableMapping[str, object] = {
        'quoting': _quoting_to_csv(options.quoting),
        'delimiter': options.delimiter,
        'quotechar': options.quotechar,
        'doublequote': options.doublequote,
        'skipinitialspace': options.skipinitialspace,
    }
    if options.escapechar is not None:
        resolved['escapechar'] = options.escapechar
    return resolved
