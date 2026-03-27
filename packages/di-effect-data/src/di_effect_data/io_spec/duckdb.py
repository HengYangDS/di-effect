"""DuckDB IO spec helpers.

Responsibility: Build DuckDB source/sink specs for pipeline metadata.
Usage: Use when describing DuckDB IO in pipeline specs.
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
    'duckdb_source',
    'duckdb_sink',
]

# ============================================================================
# Public API
# ============================================================================


def duckdb_source(
    *,
    table: Optional[str] = None,
    database: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DuckDB source spec.

    Args:
        table (Optional[str]): Optional table name.
        database (Optional[str]): Optional database path.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Source spec mapping.
    """
    payload: Dict[str, object] = {'source.type': 'duckdb'}
    if table is not None:
        payload['source.table'] = normalize_non_empty_str(table, field='source.table')
    merged = _merge_params(params, database=database)
    if merged:
        payload['source.params'] = merged
    return payload


def duckdb_sink(
    *,
    table: str,
    database: Optional[str] = None,
    mode: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DuckDB sink spec.

    Args:
        table (str): Table name.
        database (Optional[str]): Optional database path.
        mode (Optional[str]): Optional sink mode.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Sink spec mapping.
    """
    payload: Dict[str, object] = {
        'sink.type': 'duckdb',
        'sink.table': normalize_non_empty_str(table, field='sink.table'),
    }
    if database is not None:
        payload['sink.database'] = normalize_non_empty_str(database, field='sink.database')
    if mode is not None:
        payload['sink.mode'] = normalize_non_empty_str(mode, field='sink.mode')
    merged = _merge_params(params)
    if merged:
        payload['sink.params'] = merged
    return payload
