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
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_PLUGIN_NAME
from di_effect_data.metadata_keys import DDB_TABLE_OPTIONS
from di_effect_data.metadata_keys import DDB_TABLE_PARTITION
from di_effect_data.metadata_keys import DDB_TABLE_TYPE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI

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
        database (str): Database name.
        table (str): Table name.
        path (Optional[str]): Optional table path.
        mode (Optional[str]): Optional sink mode.
        table_type (Optional[str]): Optional table type.
        table_partition (Optional[Mapping[str, object]]): Optional partition config.
        table_options (Optional[Mapping[str, object]]): Optional table options.
        plugin_name (Optional[str]): Optional plugin name.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Sink spec mapping.
    """
    payload: Dict[str, object] = {
        'sink.type': 'dolphindb',
        'sink.database': normalize_non_empty_str(database, field='sink.database'),
        'sink.table': normalize_non_empty_str(table, field='sink.table'),
    }
    if path is not None:
        payload['sink.path'] = normalize_non_empty_str(path, field='sink.path')
    if mode is not None:
        payload['sink.mode'] = normalize_non_empty_str(mode, field='sink.mode')
    if table_type is not None:
        payload[DDB_TABLE_TYPE] = normalize_non_empty_str(
            table_type,
            field=DDB_TABLE_TYPE,
            lower=True,
        )
    if table_partition is not None:
        payload[DDB_TABLE_PARTITION] = dict(table_partition)
    if table_options is not None:
        payload[DDB_TABLE_OPTIONS] = dict(table_options)
    if plugin_name is not None:
        payload[DDB_PLUGIN_NAME] = normalize_non_empty_str(
            plugin_name,
            field=DDB_PLUGIN_NAME,
        )
    merged = _merge_params(params)
    if merged:
        payload['sink.params'] = merged
    return payload


def dolphindb_source(
    *,
    resource_uri: str,
    target_table: str,
    database: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
    ddb_params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a DolphinDB source spec.

    Args:
        resource_uri (str): Resource URI to execute.
        target_table (str): Target table name.
        database (Optional[str]): Optional database name.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.
        ddb_params (Optional[Mapping[str, object]]): Optional DolphinDB parameter mapping.

    Returns:
        Dict[str, object]: Source spec mapping.
    """
    resolved_uri = normalize_non_empty_str(resource_uri, field=RESOURCE_URI)
    payload: Dict[str, object] = {
        'source.type': 'dolphindb',
        RESOURCE_URI: resolved_uri,
        RESOURCE_TYPE: 'ddb',
    }
    payload[DDB_TARGET_TABLE] = normalize_non_empty_str(target_table, field=DDB_TARGET_TABLE)
    if database is not None:
        payload[DDB_DATABASE] = normalize_non_empty_str(database, field=DDB_DATABASE)
    merged = _merge_params(params)
    if merged:
        payload['source.params'] = merged
    if ddb_params:
        payload[DDB_PARAMS] = dict(ddb_params)
    return payload
