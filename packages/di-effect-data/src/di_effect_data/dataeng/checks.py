"""Data quality check catalog.

Responsibility: Define built-in quality checks and catalog helpers.
Usage: Use to enumerate checks in data workflows.
Boundary: Does not execute checks or persist results.
"""

# ============================================================================
# Imports
# ============================================================================

import math
from typing import Any
from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_data.dataeng.quality.core import DataQualityCheck

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'check_row_count',
    'check_schema_columns',
    'check_drift_psi',
    'check_drift_ks',
    'resolve_quality_checks',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_PSI_BINS = 2

# ============================================================================
# Public API
# ============================================================================


def check_row_count(
    *,
    min_rows: int = 1,
    max_rows: Optional[int] = None,
    name: str = 'row_count',
) -> DataQualityCheck:
    """Create a row count check.

    Args:
        min_rows (int): Input min rows.
        max_rows (Optional[int]): Input max rows.
        name (str): Item name.

    Returns:
        DataQualityCheck: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if min_rows < 0:
        raise ValueError('min_rows must be >= 0')
    if max_rows is not None and max_rows < min_rows:
        raise ValueError('max_rows must be >= min_rows')

    def predicate(data: Any) -> bool:
        count = _row_count(data)
        if count < min_rows:
            raise ValueError(f'row_count {count} < min_rows {min_rows}')
        if max_rows is not None and count > max_rows:
            raise ValueError(f'row_count {count} > max_rows {max_rows}')
        return True

    message = 'row_count outside expected range'
    return DataQualityCheck(name=name, predicate=predicate, message=message, code=name)


def check_schema_columns(
    expected: Sequence[str],
    *,
    allow_extra: bool = False,
    name: str = 'schema',
) -> DataQualityCheck:
    """Create a schema column check.

    Args:
        expected (Sequence[str]): Input expected.
        allow_extra (bool): Input allow extra.
        name (str): Item name.

    Returns:
        DataQualityCheck: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    expected_list = [str(item) for item in expected]
    if not expected_list:
        raise ValueError('expected columns must be non-empty')
    expected_set = set(expected_list)

    def predicate(data: Any) -> bool:
        columns = _columns(data)
        column_set = set(columns)
        missing = sorted(expected_set - column_set)
        extra = sorted(column_set - expected_set) if not allow_extra else []
        if missing or extra:
            detail = []
            if missing:
                detail.append(f'missing={",".join(missing)}')
            if extra:
                detail.append(f'extra={",".join(extra)}')
            raise ValueError('schema mismatch: ' + '; '.join(detail))
        return True

    message = 'schema mismatch'
    return DataQualityCheck(name=name, predicate=predicate, message=message, code=name)


def check_drift_psi(
    reference: Sequence[float],
    *,
    threshold: float = 0.2,
    bins: int = 10,
    name: str = 'drift_psi',
) -> DataQualityCheck:
    """Create a PSI drift check.

    Args:
        reference (Sequence[float]): Input reference.
        threshold (float): Input threshold.
        bins (int): Input bins.
        name (str): Item name.

    Returns:
        DataQualityCheck: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if bins < _MIN_PSI_BINS:
        raise ValueError(f'bins must be >= {_MIN_PSI_BINS}')
    if threshold <= 0:
        raise ValueError('threshold must be > 0')
    reference_values = _coerce_floats(_iter_values(reference))

    def predicate(data: Any) -> bool:
        current_values = _coerce_floats(_iter_values(data))
        score = _psi(current_values, reference_values, bins)
        if score > threshold:
            raise ValueError(f'psi {score:.4f} exceeds {threshold}')
        return True

    message = 'psi drift exceeds threshold'
    return DataQualityCheck(name=name, predicate=predicate, message=message, code=name)


def check_drift_ks(
    reference: Sequence[float],
    *,
    threshold: float = 0.2,
    name: str = 'drift_ks',
) -> DataQualityCheck:
    """Create a KS drift check.

    Args:
        reference (Sequence[float]): Input reference.
        threshold (float): Input threshold.
        name (str): Item name.

    Returns:
        DataQualityCheck: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if threshold <= 0:
        raise ValueError('threshold must be > 0')
    reference_values = _coerce_floats(_iter_values(reference))

    def predicate(data: Any) -> bool:
        current_values = _coerce_floats(_iter_values(data))
        score = _ks(current_values, reference_values)
        if score > threshold:
            raise ValueError(f'ks {score:.4f} exceeds {threshold}')
        return True

    message = 'ks drift exceeds threshold'
    return DataQualityCheck(name=name, predicate=predicate, message=message, code=name)


def resolve_quality_checks(
    names: Iterable[str],
    *,
    params: Optional[Mapping[str, Mapping[str, Any]]] = None,
    registry: Optional[Mapping[str, Callable[..., DataQualityCheck]]] = None,
) -> Tuple[DataQualityCheck, ...]:
    """Resolve named checks into DataQualityCheck instances.

    Args:
        names (Iterable[str]): Item names.
        params (Optional[Mapping[str, Mapping[str, Any]]]): Input params.
        registry (Optional[Mapping[str, Callable[..., DataQualityCheck]]]): Input registry.

    Returns:
        Tuple[DataQualityCheck, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    mapping: Mapping[str, Callable[..., DataQualityCheck]] = registry or _BUILTIN_CHECKS
    params_map = dict(params or {})
    items = []
    for name in names:
        if name not in mapping:
            raise ValueError(f'unknown quality check: {name}')
        kwargs = dict(params_map.get(name, {}))
        try:
            items.append(mapping[name](**kwargs))
        except TypeError as exc:
            raise ValueError(f'missing params for quality check: {name}') from exc
    return tuple(items)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_values(data: Any) -> Iterable[Any]:
    """Return iter values.

    Args:
        data (Any): Input data.

    Returns:
        Iterable[Any]: Computed result.
    """
    if isinstance(data, Mapping):
        return data.values()
    if isinstance(data, (str, bytes, bytearray)):
        return (data,)
    if hasattr(data, '__iter__'):
        return cast(Iterable[Any], data)
    return (data,)


def _coerce_floats(values: Iterable[Any]) -> Tuple[float, ...]:
    """Coerce floats.

    Args:
        values (Iterable[Any]): Input values.

    Returns:
        Tuple[float, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    items = []
    for value in values:
        try:
            items.append(float(value))
        except (TypeError, ValueError) as exc:
            raise ValueError('drift check requires numeric values') from exc
    if not items:
        raise ValueError('drift check requires a non-empty sequence')
    return tuple(items)


def _row_count(data: Any) -> int:
    """Return row count.

    Args:
        data (Any): Input data.

    Returns:
        int: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    shape = getattr(data, 'shape', None)
    if isinstance(shape, tuple) and shape:
        return int(shape[0])
    if hasattr(data, '__len__'):
        return len(data)
    raise TypeError('row_count requires __len__ or shape')


def _columns(data: Any) -> Tuple[str, ...]:
    """Return columns.

    Args:
        data (Any): Input data.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
        TypeError: Raised when the operation fails.
    """
    if isinstance(data, Mapping):
        return tuple(str(item) for item in data)
    if isinstance(data, (list, tuple)):
        if not data:
            raise ValueError('schema check requires non-empty rows for list input')
        first = data[0]
        if isinstance(first, Mapping):
            return tuple(str(item) for item in first)
        mapping = getattr(first, '_mapping', None)
        if mapping is not None:
            return tuple(str(item) for item in mapping)
    columns = getattr(data, 'columns', None)
    if columns is not None:
        return tuple(str(item) for item in columns)
    schema = getattr(data, 'schema', None)
    names = getattr(schema, 'names', None) if schema is not None else None
    if names is not None:
        return tuple(str(item) for item in names)
    raise TypeError('schema check requires mapping or columns-like object')


def _psi(current: Sequence[float], reference: Sequence[float], bins: int) -> float:
    """Return psi.

    Args:
        current (Sequence[float]): Input current.
        reference (Sequence[float]): Input reference.
        bins (int): Input bins.

    Returns:
        float: Computed result.
    """
    min_val = min((*current, *reference))
    max_val = max((*current, *reference))
    if min_val == max_val:
        return 0.0
    step = (max_val - min_val) / float(bins)
    counts_current = [0] * bins
    counts_reference = [0] * bins
    for value in current:
        idx = int((value - min_val) / step)
        if idx >= bins:
            idx = bins - 1
        counts_current[idx] += 1
    for value in reference:
        idx = int((value - min_val) / step)
        if idx >= bins:
            idx = bins - 1
        counts_reference[idx] += 1
    eps = 1e-6
    total_current = float(len(current))
    total_reference = float(len(reference))
    score = 0.0
    for c_count, r_count in zip(counts_current, counts_reference):
        p = c_count / total_current if c_count else eps
        q = r_count / total_reference if r_count else eps
        score += (p - q) * math.log(p / q)
    return score


def _ks(current: Sequence[float], reference: Sequence[float]) -> float:
    """Return ks.

    Args:
        current (Sequence[float]): Input current.
        reference (Sequence[float]): Input reference.

    Returns:
        float: Computed result.
    """
    current_sorted = sorted(current)
    reference_sorted = sorted(reference)
    n_current = len(current_sorted)
    n_reference = len(reference_sorted)
    i = 0
    j = 0
    max_diff = 0.0
    while i < n_current and j < n_reference:
        if current_sorted[i] <= reference_sorted[j]:
            i += 1
        else:
            j += 1
        diff = abs(i / float(n_current) - j / float(n_reference))
        max_diff = max(max_diff, diff)
    if i < n_current:
        diff = abs(1.0 - j / float(n_reference))
        max_diff = max(max_diff, diff)
    if j < n_reference:
        diff = abs(i / float(n_current) - 1.0)
        max_diff = max(max_diff, diff)
    return max_diff


# ============================================================================
# Module State
# ============================================================================

_BUILTIN_CHECKS: Mapping[str, Callable[..., DataQualityCheck]] = {
    'row_count': check_row_count,
    'schema': check_schema_columns,
    'drift_psi': check_drift_psi,
    'drift_ks': check_drift_ks,
}
