"""DolphinDB IO spec helpers.

Responsibility: Build DolphinDB source/sink specs for pipeline metadata.
Usage: Use when describing DolphinDB IO in pipeline specs.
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
    'dolphindb_sink',
    'dolphindb_source',
]

# ============================================================================
# Public API
# ============================================================================


def dolphindb_sink(
    *,
    database: str,
    table: str,
    path: Optional[str] = None,
    mode: Optional[str] = None,
    table_type: Optional[str] = None,
    table_partition: Optional[Mapping[str, object]] = None,
    table_options: Optional[Mapping[str, object]] = None,
    plugin_name: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DolphinDB sink spec.

    Args:
        database: Database name.
        table: Table name.
        path: Optional table path.
        mode: Optional sink mode.
        table_type: Optional table type.
        table_partition: Optional partition config.
        table_options: Optional table options.
        plugin_name: Optional plugin name.
        params: Optional parameter mapping.

    Returns:
        Sink spec mapping.
    """
    payload: Dict[str, object] = {
        'type': 'dolphindb',
        'database': normalize_non_empty_str(database, field='sink.database'),
        'table': normalize_non_empty_str(table, field='sink.table'),
    }
    if path is not None:
        payload['path'] = normalize_non_empty_str(path, field='sink.path')
    if mode is not None:
        payload['mode'] = normalize_non_empty_str(mode, field='sink.mode')
    if table_type is not None:
        payload['ddb.table.type'] = normalize_non_empty_str(
            table_type,
            field='ddb.table.type',
            lower=True,
        )
    if table_partition is not None:
        payload['ddb.table.partition'] = dict(table_partition)
    if table_options is not None:
        payload['ddb.table.options'] = dict(table_options)
    if plugin_name is not None:
        payload['ddb.plugin.name'] = normalize_non_empty_str(plugin_name, field='ddb.plugin.name')
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    return payload


def dolphindb_source(
    *,
    script_path: str,
    target_table: str,
    database: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
    ddb_params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DolphinDB source spec.

    Args:
        script_path: Script path to execute.
        target_table: Target table name.
        database: Optional database name.
        params: Optional parameter mapping.
        ddb_params: Optional DolphinDB parameter mapping.

    Returns:
        Source spec mapping.
    """
    payload: Dict[str, object] = {
        'type': 'dolphindb',
        'ddb.script.path': normalize_non_empty_str(script_path, field='ddb.script.path'),
    }
    payload['ddb.target.table'] = normalize_non_empty_str(target_table, field='ddb.target.table')
    if database is not None:
        payload['ddb.database'] = normalize_non_empty_str(database, field='ddb.database')
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    if ddb_params:
        payload['ddb.params'] = dict(ddb_params)
    return payload
