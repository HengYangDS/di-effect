"""CSV option normalization for IO connectors.

Responsibility: Adapt CSV option normalization for IO connectors.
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

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.chars import normalize_optional_char

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CSVOptions',
    'resolve_csv_options',
    'resolve_csv_reader_options',
    'resolve_csv_writer_options',
    'resolve_csv_pandas_options',
    'resolve_csv_polars_options',
]

# ============================================================================
# Types and Constants
# ============================================================================

_CSV_QUOTING_FROM_STR = {
    'none': csv.QUOTE_NONE,
    'minimal': csv.QUOTE_MINIMAL,
    'all': csv.QUOTE_ALL,
    'nonnumeric': csv.QUOTE_NONNUMERIC,
}

_CSV_QUOTING_TO_STR = {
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
    """Normalized CSV options shared across IO engines.

    Attributes:
        delimiter (str): Field delimiter character.
        quotechar (str): Quote character for values.
        escapechar (Optional[str]): Escape character override.
        quoting (str): Quoting mode name.
        doublequote (bool): Whether to double-escape quotes.
        skipinitialspace (bool): Whether to skip spaces after delimiters.
        lineterminator (str): Line terminator string.
        strict (bool): Whether to raise on malformed CSV input.
        fieldnames (Optional[Sequence[str]]): Optional field names for readers.
        extrasaction (Optional[str]): Action for extra fields.
        restval (Optional[object]): Default for missing fields.
    """

    delimiter: str = ','
    quotechar: str = '"'
    escapechar: Optional[str] = None
    quoting: str = 'none'
    doublequote: bool = True
    skipinitialspace: bool = False
    lineterminator: str = '\n'
    strict: bool = False
    fieldnames: Optional[Sequence[str]] = None
    extrasaction: Optional[str] = 'raise'
    restval: Optional[object] = ''


def resolve_csv_options(params: Optional[Mapping[str, object]] = None) -> CSVOptions:
    """Normalize generic CSV options from parameter mapping.

    Args:
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        CSVOptions: Normalized `CSVOptions` instance.

    Raises:
        TypeError: If parameter types are invalid.
        ValueError: If parameter values are invalid.
    """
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

    fieldnames = active.get('csv.fieldnames')
    if fieldnames is not None:
        if not isinstance(fieldnames, (list, tuple)):
            raise TypeError('csv.fieldnames must be a list or tuple')
        fieldnames = list(fieldnames)

    extrasaction = active.get('csv.extrasaction')
    if extrasaction is None:
        extrasaction = 'raise'
    normalized = str(extrasaction).strip().lower()
    if normalized not in ('raise', 'ignore'):
        raise ValueError('csv.extrasaction must be "raise" or "ignore"')
    extrasaction = normalized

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
    """Resolve stdlib CSV reader options from parameters.

    Args:
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        MutableMapping[str, object]: Mapping of stdlib CSV reader options.
    """
    options = resolve_csv_options(params)
    resolved = _resolve_common_stdlib_options(options)
    resolved['strict'] = options.strict
    if options.fieldnames is not None:
        resolved['fieldnames'] = list(options.fieldnames)
    return resolved


def resolve_csv_writer_options(
    params: Optional[Mapping[str, object]] = None,
) -> Tuple[MutableMapping[str, object], Optional[Sequence[str]]]:
    """Resolve stdlib CSV writer options and fieldnames.

    Args:
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Tuple[MutableMapping[str, object], Optional[Sequence[str]]]: Writer options and optional field names.
    """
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
    """Resolve pandas CSV options from parameters.

    Args:
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        MutableMapping[str, object]: Mapping of pandas CSV options.
    """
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
    """Resolve Polars CSV options from parameters.

    Args:
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        MutableMapping[str, object]: Mapping of Polars CSV options.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_params(params: Optional[Mapping[str, object]]) -> MutableMapping[str, object]:
    """Ensure params.

    Args:
        params (Optional[Mapping[str, object]]): Optional CSV parameter mapping.

    Returns:
        MutableMapping[str, object]: Mutable copy of the parameter mapping.

    Raises:
        TypeError: If `params` is not a mapping.
    """
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError('csv params must be a mapping')
    return dict(params)


def _resolve_csv_bool(params: Mapping[str, object], key: str, default: bool) -> bool:
    """Resolve a boolean CSV option.

    Args:
        params (Mapping[str, object]): CSV parameter mapping.
        key (str): Parameter key to resolve.
        default (bool): Default value when the key is missing.

    Returns:
        bool: Resolved boolean value.

    Raises:
        TypeError: If the configured value cannot be interpreted as boolean.
    """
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
    """Resolve a required single-character CSV option.

    Args:
        params (Mapping[str, object]): CSV parameter mapping.
        key (str): Parameter key to resolve.
        default (str): Default value when the key is missing.

    Returns:
        str: Resolved single-character value.
    """
    if key in params:
        value = normalize_optional_char(params.get(key), field=key)
        return value if value is not None else default
    return default


def _resolve_csv_optional_char(params: Mapping[str, object], key: str) -> Optional[str]:
    """Resolve an optional single-character CSV option.

    Args:
        params (Mapping[str, object]): CSV parameter mapping.
        key (str): Parameter key to resolve.

    Returns:
        Optional[str]: Resolved single-character value or `None`.
    """
    if key not in params:
        return None
    return normalize_optional_char(params.get(key), field=key)


def _resolve_csv_quoting(value: object) -> str:
    """Resolve CSV quoting mode.

    Args:
        value (object): Raw quoting configuration value.

    Returns:
        str: Normalized quoting mode name.

    Raises:
        ValueError: If the quoting value is unsupported.
    """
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


def _quoting_to_csv(quoting: str) -> int:
    """Return stdlib CSV quoting constant.

    Args:
        quoting (str): Normalized quoting mode name.

    Returns:
        int: Stdlib `csv` quoting constant.

    Raises:
        ValueError: If the quoting mode is unsupported.
    """
    if quoting in _CSV_QUOTING_FROM_STR:
        return _CSV_QUOTING_FROM_STR[quoting]
    raise ValueError('csv.quoting must be one of: none, minimal, all, nonnumeric')


def _resolve_common_stdlib_options(options: CSVOptions) -> MutableMapping[str, object]:
    """Resolve common stdlib options.

    Args:
        options (CSVOptions): Normalized CSV options.

    Returns:
        MutableMapping[str, object]: Common stdlib CSV options mapping.
    """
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
