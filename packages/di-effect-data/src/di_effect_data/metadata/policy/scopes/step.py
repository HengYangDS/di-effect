"""Step-level metadata policy semantics.

Responsibility: Validate step metadata to prevent inconsistent IO/runtime policy states.
Usage: Call during policy evaluation to surface step-level semantic issues.
Boundary: Does not execute step logic or perform runtime IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_core.diagnostics.validation import issue
from di_effect_data.io.connectors.semantics import CONNECTOR_BINLOG
from di_effect_data.io.connectors.semantics import CONNECTOR_DOLPHINDB
from di_effect_data.io.connectors.semantics import CONNECTOR_MEMMAP
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_PREFIX
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_BINLOG_FILE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_BINLOG_POS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_MYSQL_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_MYSQL_SERVER_ID_KEY
from di_effect_data.io.connectors.semantics import SOURCE_MYSQL_TABLE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PREFIX
from di_effect_data.io.connectors.semantics import SOURCE_START_MODE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import sink_field_requirements
from di_effect_data.io.connectors.semantics import source_field_requirements
from di_effect_data.memmap.spec.layout import ALLOWED_LAYOUTS
from di_effect_data.memmap.spec.layout import ALLOWED_MODES
from di_effect_data.memmap.spec.layout import ALLOWED_ORDERS
from di_effect_data.memmap.spec.metadata import MEMMAP_DTYPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_LAYOUT_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_MODE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_OFFSET_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_ORDER_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHAPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHARD_ROWS_KEY
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_DDB
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_SQL
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.metadata.policy.requirements import as_int_value
from di_effect_data.metadata.policy.requirements import require_any_when
from di_effect_data.metadata.policy.requirements import require_positive_int
from di_effect_data.metadata.policy.requirements import require_when
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri

# ============================================================================
# Public API
# ============================================================================


def validate_step_semantics(metadata: Mapping[str, object], strict: bool) -> list:
    """Validate step metadata semantics."""
    issues = []
    resource_uri = metadata.get(RESOURCE_URI)
    if (
        strict
        and resource_uri is not None
        and (not isinstance(resource_uri, str) or not is_resource_uri(resource_uri))
    ):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"{RESOURCE_URI} must be a res:// URI",
                key=RESOURCE_URI,
            )
        )
    issues.extend(_validate_sql_semantics(metadata))
    issues.extend(_validate_ddb_semantics(metadata))
    issues.extend(_validate_source_semantics(metadata))
    issues.extend(_validate_sink_semantics(metadata))
    issues.extend(_validate_memmap_semantics(metadata))
    issues.extend(_validate_checkpoint_semantics(metadata))
    issues.extend(_validate_cache_semantics(metadata))
    issues.extend(_validate_observability_semantics(metadata))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _infer_resource_type(value: object) -> object:
    """Infer resource type from a resource URI."""
    if isinstance(value, str) and is_resource_uri(value):
        try:
            return parse_resource_uri(value).type
        except ValueError:
            return None
    return None


def _validate_sql_semantics(metadata: Mapping[str, object]) -> list:
    """Validate sql semantics."""
    issues = []
    sql_dialect = metadata.get(SQL_DIALECT)
    sql_mode = metadata.get(SQL_MODE)
    resource_uri = metadata.get(RESOURCE_URI)
    resource_type = metadata.get(RESOURCE_TYPE)
    inferred_type = _infer_resource_type(resource_uri)
    uses_sql = (
        sql_dialect is not None
        or sql_mode is not None
        or RESOURCE_TYPE_SQL in (resource_type, inferred_type)
    )
    require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=uses_sql,
        message=f"{RESOURCE_URI} is required for SQL steps",
    )
    if uses_sql and resource_type is not None and str(resource_type) != RESOURCE_TYPE_SQL:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"{RESOURCE_TYPE} must be {RESOURCE_TYPE_SQL} for SQL steps",
                key=RESOURCE_TYPE,
            )
        )
    require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=bool(sql_mode),
        message=f"{SQL_MODE} requires {RESOURCE_URI}",
    )
    return issues


def _validate_ddb_semantics(metadata: Mapping[str, object]) -> list:
    """Validate ddb semantics."""
    issues = []
    resource_uri = metadata.get(RESOURCE_URI)
    ddb_target = metadata.get(DDB_TARGET_TABLE)
    resource_type = metadata.get(RESOURCE_TYPE)
    inferred_type = _infer_resource_type(resource_uri)
    uses_ddb = ddb_target is not None or RESOURCE_TYPE_DDB in (resource_type, inferred_type)
    requires_target = resource_uri and (
        RESOURCE_TYPE_DDB in (resource_type, inferred_type) or ddb_target is not None
    )
    require_when(
        metadata,
        issues,
        key=DDB_TARGET_TABLE,
        condition=bool(requires_target),
        message=f"{DDB_TARGET_TABLE} is required when {RESOURCE_URI} is set",
    )
    require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=ddb_target is not None,
        message=f"{RESOURCE_URI} is required when {DDB_TARGET_TABLE} is set",
    )
    require_when(
        metadata,
        issues,
        key=RESOURCE_URI,
        condition=uses_ddb and ddb_target is None,
        message=f"{RESOURCE_URI} is required for dolphindb steps",
    )
    if uses_ddb and resource_type is not None and str(resource_type) != RESOURCE_TYPE_DDB:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"{RESOURCE_TYPE} must be {RESOURCE_TYPE_DDB} for dolphindb steps",
                key=RESOURCE_TYPE,
            )
        )
    return issues


def _validate_source_semantics(metadata: Mapping[str, object]) -> list:
    """Validate source semantics."""
    issues = []
    source_keys = [
        key for key in metadata if isinstance(key, str) and key.startswith(SOURCE_PREFIX)
    ]
    source_type = metadata.get(SOURCE_TYPE_KEY)
    if source_keys and not source_type:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"{SOURCE_TYPE_KEY} is required when source metadata is set",
                key=SOURCE_TYPE_KEY,
            )
        )
    _apply_connector_field_requirements(
        metadata,
        issues,
        connector_type=source_type,
        direction="source",
        requirements=source_field_requirements(),
    )
    if source_type == CONNECTOR_BINLOG:
        issues.extend(_validate_binlog_source_semantics(metadata))
    return issues


def _validate_sink_semantics(metadata: Mapping[str, object]) -> list:
    """Validate sink semantics."""
    issues = []
    sink_keys = [key for key in metadata if isinstance(key, str) and key.startswith(SINK_PREFIX)]
    sink_type = metadata.get(SINK_TYPE_KEY)
    if sink_keys and not sink_type:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"{SINK_TYPE_KEY} is required when sink metadata is set",
                key=SINK_TYPE_KEY,
            )
        )
    _apply_connector_field_requirements(
        metadata,
        issues,
        connector_type=sink_type,
        direction="sink",
        requirements=sink_field_requirements(),
    )
    require_when(
        metadata,
        issues,
        key=SINK_PATH_KEY,
        condition=sink_type == CONNECTOR_DOLPHINDB and RESOURCE_URI not in metadata,
        message=(
            f"{SINK_PATH_KEY} is required when {SINK_TYPE_KEY}={CONNECTOR_DOLPHINDB} "
            f"without {RESOURCE_URI}"
        ),
    )
    return issues


def _apply_connector_field_requirements(
    metadata: Mapping[str, object],
    issues: list,
    *,
    connector_type: object,
    direction: str,
    requirements: tuple,
) -> None:
    """Apply SSOT connector field requirements for one source/sink type."""
    for requirement in requirements:
        condition = connector_type == requirement.connector_type
        if requirement.any_fields:
            require_any_when(
                metadata,
                issues,
                keys=requirement.any_fields,
                condition=condition,
                message=requirement.any_message(direction=direction),
                issue_key=requirement.issue_key or requirement.any_fields[0],
            )
        for key in requirement.required_fields:
            require_when(
                metadata,
                issues,
                key=key,
                condition=condition,
                message=requirement.required_message(key, direction=direction),
            )


def _validate_memmap_semantics(metadata: Mapping[str, object]) -> list:
    """Validate memmap-specific semantics."""
    issues = []
    source_type = metadata.get(SOURCE_TYPE_KEY)
    sink_type = metadata.get(SINK_TYPE_KEY)
    uses_memmap = CONNECTOR_MEMMAP in (source_type, sink_type)
    require_when(
        metadata,
        issues,
        key=MEMMAP_DTYPE_KEY,
        condition=uses_memmap,
        message=f"{MEMMAP_DTYPE_KEY} is required for memmap",
    )
    require_when(
        metadata,
        issues,
        key=MEMMAP_SHAPE_KEY,
        condition=uses_memmap,
        message=f"{MEMMAP_SHAPE_KEY} is required for memmap",
    )
    if MEMMAP_MODE_KEY in metadata and metadata.get(MEMMAP_MODE_KEY) not in ALLOWED_MODES:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="{} must be one of: {}".format(
                    MEMMAP_MODE_KEY,
                    ", ".join(ALLOWED_MODES),
                ),
                key=MEMMAP_MODE_KEY,
            )
        )
    if MEMMAP_ORDER_KEY in metadata and metadata.get(MEMMAP_ORDER_KEY) not in ALLOWED_ORDERS:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="{} must be one of: {}".format(
                    MEMMAP_ORDER_KEY,
                    ", ".join(ALLOWED_ORDERS),
                ),
                key=MEMMAP_ORDER_KEY,
            )
        )
    if MEMMAP_LAYOUT_KEY in metadata and metadata.get(MEMMAP_LAYOUT_KEY) not in ALLOWED_LAYOUTS:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="{} must be one of: {}".format(
                    MEMMAP_LAYOUT_KEY,
                    ", ".join(ALLOWED_LAYOUTS),
                ),
                key=MEMMAP_LAYOUT_KEY,
            )
        )
    if MEMMAP_OFFSET_KEY in metadata:
        offset = as_int_value(metadata.get(MEMMAP_OFFSET_KEY))
        if offset is None or offset < 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=f"{MEMMAP_OFFSET_KEY} must be a non-negative integer",
                    key=MEMMAP_OFFSET_KEY,
                )
            )
    if MEMMAP_SHARD_ROWS_KEY in metadata:
        shard_rows = as_int_value(metadata.get(MEMMAP_SHARD_ROWS_KEY))
        if shard_rows is None or shard_rows <= 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=f"{MEMMAP_SHARD_ROWS_KEY} must be a positive integer",
                    key=MEMMAP_SHARD_ROWS_KEY,
                )
            )
    return issues


def _validate_checkpoint_semantics(metadata: Mapping[str, object]) -> list:
    """Validate checkpoint semantics."""
    issues = []
    store_type = metadata.get("checkpoint.store.type")
    store_uri = metadata.get("checkpoint.store.uri")
    if store_type and not store_uri:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="checkpoint.store.uri is required when checkpoint.store.type is set",
                key="checkpoint.store.uri",
            )
        )
    if store_uri and not store_type:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="checkpoint.store.type is required when checkpoint.store.uri is set",
                key="checkpoint.store.type",
            )
        )
    return issues


def _validate_cache_semantics(metadata: Mapping[str, object]) -> list:
    """Validate cache semantics."""
    issues = []
    require_positive_int(
        metadata,
        issues,
        key="cache.ttl_s",
        message="cache.ttl_s must be positive",
    )
    return issues


def _validate_observability_semantics(metadata: Mapping[str, object]) -> list:
    """Validate observability semantics."""
    issues = []
    if "obs.volume.min" in metadata and "obs.volume.max" in metadata:
        min_val = metadata.get("obs.volume.min")
        max_val = metadata.get("obs.volume.max")
        min_int = as_int_value(min_val)
        max_int = as_int_value(max_val)
        if min_int is not None and max_int is not None and min_int > max_int:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message="obs.volume.min cannot exceed obs.volume.max",
                    key="obs.volume.min",
                )
            )
    return issues


def _validate_binlog_source_semantics(metadata: Mapping[str, object]) -> list:
    """Validate binlog source semantics."""
    issues = []
    require_when(
        metadata,
        issues,
        key=SOURCE_MYSQL_DATABASE_KEY,
        condition=True,
        message=(
            f"{SOURCE_MYSQL_DATABASE_KEY} is required when {SOURCE_TYPE_KEY}={CONNECTOR_BINLOG}"
        ),
    )
    require_when(
        metadata,
        issues,
        key=SOURCE_MYSQL_TABLE_KEY,
        condition=True,
        message=f"{SOURCE_MYSQL_TABLE_KEY} is required when {SOURCE_TYPE_KEY}={CONNECTOR_BINLOG}",
    )
    require_positive_int(
        metadata,
        issues,
        key=SOURCE_MYSQL_SERVER_ID_KEY,
        message=f"{SOURCE_MYSQL_SERVER_ID_KEY} must be positive",
    )
    require_when(
        metadata,
        issues,
        key=SOURCE_BINLOG_FILE_KEY,
        condition=bool(metadata.get(SOURCE_BINLOG_POS_KEY) is not None),
        message=f"{SOURCE_BINLOG_FILE_KEY} is required when {SOURCE_BINLOG_POS_KEY} is set",
    )
    if metadata.get(SOURCE_START_MODE_KEY) == "position":
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=(
                    f"{SOURCE_START_MODE_KEY}=position is not supported; use "
                    f"{SOURCE_BINLOG_FILE_KEY}/{SOURCE_BINLOG_POS_KEY}"
                ),
                key=SOURCE_START_MODE_KEY,
            )
        )
    return issues
