"""CSV option normalization for IO connectors.

Responsibility: Normalize the domain option contract consumed by row-oriented CSV IO.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import csv
from collections.abc import Mapping
from collections.abc import MutableMapping
from collections.abc import Sequence
from typing import Literal

from attrs import frozen

from di_effect_core.normalize.chars import normalize_optional_char

# ============================================================================
# Types and Constants
# ============================================================================

_CSVExtrasAction = Literal["raise", "ignore"]
_CSVQuotingValue = Literal[0, 1, 2, 3]
_CSV_QUOTING_FROM_STR: Mapping[str, _CSVQuotingValue] = {
    "none": csv.QUOTE_NONE,
    "minimal": csv.QUOTE_MINIMAL,
    "all": csv.QUOTE_ALL,
    "nonnumeric": csv.QUOTE_NONNUMERIC,
}
_CSV_QUOTING_TO_STR: Mapping[int, str] = {
    value: name for name, value in _CSV_QUOTING_FROM_STR.items()
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class CSVOptions:
    """Normalized CSV options for row-oriented IO."""

    delimiter: str = ","
    quotechar: str = '"'
    escapechar: str | None = None
    quoting: str = "none"
    doublequote: bool = True
    skipinitialspace: bool = False
    lineterminator: str = "\n"
    strict: bool = False
    fieldnames: Sequence[str] | None = None
    extrasaction: _CSVExtrasAction | None = "raise"
    restval: object | None = ""


def resolve_csv_options(params: Mapping[str, object] | None = None) -> CSVOptions:
    """Normalize generic CSV options from parameter mapping."""
    active = _ensure_params(params)
    quoting = _resolve_csv_quoting(active.get("csv.quoting"))
    escapechar = _resolve_csv_optional_char(active, "csv.escapechar")
    if quoting == "none" and escapechar is None:
        escapechar = "\\"

    delimiter = _resolve_csv_char(active, "csv.delimiter", ",")
    quotechar = _resolve_csv_char(active, "csv.quotechar", '"')
    doublequote = _resolve_csv_bool(active, "csv.doublequote", default=True)
    skipinitialspace = _resolve_csv_bool(active, "csv.skipinitialspace", default=False)
    strict = _resolve_csv_bool(active, "csv.strict", default=False)
    lineterminator = active.get("csv.lineterminator")
    lineterminator = "\n" if lineterminator is None else str(lineterminator)

    fieldnames = _resolve_csv_fieldnames(active.get("csv.fieldnames"))

    extrasaction = _resolve_csv_extrasaction(active.get("csv.extrasaction"))

    restval = active.get("csv.restval", "")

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


def csv_quoting_value(quoting: str) -> _CSVQuotingValue:
    """Return the stdlib CSV quoting constant for one normalized quoting name."""
    if quoting in _CSV_QUOTING_FROM_STR:
        return _CSV_QUOTING_FROM_STR[quoting]
    raise ValueError("csv.quoting must be one of: none, minimal, all, nonnumeric")


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_params(params: Mapping[str, object] | None) -> MutableMapping[str, object]:
    """Ensure params."""
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError("csv params must be a mapping")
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
        if normalized in ("1", "true", "yes", "on"):
            return True
        if normalized in ("0", "false", "no", "off"):
            return False
    raise TypeError(f"{key} must be a boolean")


def _resolve_csv_char(params: Mapping[str, object], key: str, default: str) -> str:
    """Resolve a required single-character CSV option."""
    if key in params:
        value = normalize_optional_char(params.get(key), field=key)
        return value if value is not None else default
    return default


def _resolve_csv_optional_char(params: Mapping[str, object], key: str) -> str | None:
    """Resolve an optional single-character CSV option."""
    if key not in params:
        return None
    return normalize_optional_char(params.get(key), field=key)


def _resolve_csv_fieldnames(value: object) -> Sequence[str] | None:
    """Resolve optional CSV field names."""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)):
        raise TypeError("csv.fieldnames must be a list or tuple")
    fieldnames = []
    for item in value:
        if not isinstance(item, str):
            raise TypeError("csv.fieldnames entries must be strings")
        fieldnames.append(item)
    return fieldnames


def _resolve_csv_extrasaction(value: object) -> _CSVExtrasAction:
    """Resolve the DictWriter extrasaction option."""
    if value is None:
        return "raise"
    normalized = str(value).strip().lower()
    if normalized == "raise":
        return "raise"
    if normalized == "ignore":
        return "ignore"
    raise ValueError('csv.extrasaction must be "raise" or "ignore"')


def _resolve_csv_quoting(value: object) -> str:
    """Resolve CSV quoting mode."""
    if value is None:
        return "none"
    if isinstance(value, int):
        if value in _CSV_QUOTING_TO_STR:
            return _CSV_QUOTING_TO_STR[value]
        raise ValueError("csv.quoting must be one of: none, minimal, all, nonnumeric")
    if isinstance(value, str):
        key = value.strip().lower()
        key = key.removeprefix("quote_")
        if key in _CSV_QUOTING_FROM_STR:
            return key
    raise ValueError("csv.quoting must be one of: none, minimal, all, nonnumeric")
