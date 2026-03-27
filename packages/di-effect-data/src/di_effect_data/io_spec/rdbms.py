"""RDBMS IO spec helpers.

Responsibility: Build RDBMS source/sink specs for pipeline metadata.
Usage: Use when describing relational database IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io_spec._shared import _merge_params

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'rdbms_source',
    'rdbms_sink',
]

# ============================================================================
# Public API
# ============================================================================


def rdbms_source(
    *,
    table: Optional[str] = None,
    database: Optional[str] = None,
    uri: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an RDBMS source spec.

    Args:
        table (Optional[str]): Optional table name.
        database (Optional[str]): Optional database name.
        uri (Optional[str]): Optional connection URI.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Source spec mapping.
    """
    payload: Dict[str, object] = {'source.type': 'rdbms'}
    if table is not None:
        payload['source.table'] = normalize_non_empty_str(table, field='source.table')
    if uri is not None:
        payload['source.uri'] = normalize_non_empty_str(uri, field='source.uri')
    merged = _merge_params(params, database=database)
    if merged:
        payload['source.params'] = merged
    return payload


def rdbms_sink(
    *,
    table: str,
    database: Optional[str] = None,
    uri: Optional[str] = None,
    mode: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an RDBMS sink spec.

    Args:
        table (str): Table name.
        database (Optional[str]): Optional database name.
        uri (Optional[str]): Optional connection URI.
        mode (Optional[str]): Optional sink mode.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Sink spec mapping.
    """
    payload: Dict[str, object] = {
        'sink.type': 'rdbms',
        'sink.table': normalize_non_empty_str(table, field='sink.table'),
    }
    if uri is not None:
        payload['sink.uri'] = normalize_non_empty_str(uri, field='sink.uri')
    if mode is not None:
        payload['sink.mode'] = normalize_non_empty_str(mode, field='sink.mode')
    merged = _merge_params(params, database=database)
    if merged:
        payload['sink.params'] = merged
    return payload
