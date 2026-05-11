"""Connector metadata semantics.

Responsibility: Own source/sink type field requirements shared by IO specs and metadata policy.
Usage: Import from connector registration and policy validators when routing by connector type.
Boundary: Static connector semantics only; no runtime IO, SDK probing, or payload decoding.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Types and Constants
# ============================================================================

CONNECTOR_API = 'api'
CONNECTOR_BINLOG = 'binlog'
CONNECTOR_DOLPHINDB = 'dolphindb'
CONNECTOR_DUCKDB = 'duckdb'
CONNECTOR_FILE = 'file'
CONNECTOR_FTP = 'ftp'
CONNECTOR_KAFKA = 'kafka'
CONNECTOR_MEMMAP = 'memmap'
CONNECTOR_OSS = 'oss'
CONNECTOR_RDBMS = 'rdbms'
CONNECTOR_REDIS = 'redis'
CONNECTOR_S3 = 's3'
CONNECTOR_SFTP = 'sftp'
DIRECTION_SINK = 'sink'
DIRECTION_SOURCE = 'source'
SINK_PREFIX = 'sink.'
SINK_COLUMNS_KEY = 'sink.columns'
SINK_DATABASE_KEY = 'sink.database'
SINK_FORMAT_KEY = 'sink.format'
SINK_MODE_KEY = 'sink.mode'
SINK_PARAMS_KEY = 'sink.params'
SINK_PATH_KEY = 'sink.path'
SINK_TABLE_KEY = 'sink.table'
SINK_TYPE_KEY = 'sink.type'
SINK_URI_KEY = 'sink.uri'
SOURCE_PREFIX = 'source.'
SOURCE_BINLOG_FILE_KEY = 'source.binlog.file'
SOURCE_BINLOG_POS_KEY = 'source.binlog.pos'
SOURCE_FORMAT_KEY = 'source.format'
SOURCE_MYSQL_DATABASE_KEY = 'source.mysql.database'
SOURCE_MYSQL_SERVER_ID_KEY = 'source.mysql.server_id'
SOURCE_MYSQL_TABLE_KEY = 'source.mysql.table'
SOURCE_PARAMS_KEY = 'source.params'
SOURCE_PATH_KEY = 'source.path'
SOURCE_PK_KEY = 'source.pk'
SOURCE_RETRY_ATTEMPTS_KEY = 'source.retry.attempts'
SOURCE_RETRY_BACKOFF_KEY = 'source.retry.backoff'
SOURCE_RETRY_JITTER_S_KEY = 'source.retry.jitter_s'
SOURCE_RETRY_MAX_WAIT_S_KEY = 'source.retry.max_wait_s'
SOURCE_RETRY_ON_STATUS_KEY = 'source.retry.on_status'
SOURCE_RETRY_WAIT_S_KEY = 'source.retry.wait_s'
SOURCE_START_MODE_KEY = 'source.start_mode'
SOURCE_TABLE_KEY = 'source.table'
SOURCE_TYPE_KEY = 'source.type'
SOURCE_URI_KEY = 'source.uri'
SOURCE_URL_KEY = 'source.url'

# ============================================================================
# Public API
# ============================================================================


@frozen
class ConnectorFieldRequirement:
    """Required metadata fields for one source or sink connector type."""

    connector_type: str
    required_fields: Tuple[str, ...] = ()
    any_fields: Tuple[str, ...] = ()
    issue_key: Optional[str] = None

    def required_message(self, field: str, *, direction: str) -> str:
        """Return the canonical missing-field message for one required field."""
        return f'{field} is required when {direction}.type={self.connector_type}'

    def any_message(self, *, direction: str) -> str:
        """Return the canonical missing-any-field message."""
        fields = ' or '.join(self.any_fields)
        return f'{fields} is required when {direction}.type={self.connector_type}'


def object_store_connector_kinds() -> Tuple[str, ...]:
    """Return connector types implemented by object-store registration."""
    return _OBJECT_STORE_CONNECTOR_KINDS


def connector_field_key(direction: str, field: str) -> str:
    """Return the canonical metadata key for one connector direction and field suffix."""
    if not field or field.startswith('.') or field.endswith('.'):
        raise ValueError('field suffix must be non-empty and unqualified')
    return f'{connector_prefix(direction)}{field}'


def connector_prefix(direction: str) -> str:
    """Return the canonical metadata prefix for one connector direction."""
    try:
        return _CONNECTOR_DIRECTION_PREFIXES[direction]
    except KeyError as exc:
        raise ValueError('connector direction must be source or sink') from exc


def connector_type_key(direction: str) -> str:
    """Return the canonical type metadata key for one connector direction."""
    try:
        return _CONNECTOR_DIRECTION_TYPE_KEYS[direction]
    except KeyError as exc:
        raise ValueError('connector direction must be source or sink') from exc


def source_field_requirements() -> Tuple[ConnectorFieldRequirement, ...]:
    """Return source connector field requirements."""
    return _SOURCE_FIELD_REQUIREMENTS


def source_connector_types() -> Tuple[str, ...]:
    """Return connector types supported as sources."""
    return tuple(item.connector_type for item in _SOURCE_FIELD_REQUIREMENTS)


def sink_field_requirements() -> Tuple[ConnectorFieldRequirement, ...]:
    """Return sink connector field requirements."""
    return _SINK_FIELD_REQUIREMENTS


def sink_connector_types() -> Tuple[str, ...]:
    """Return connector types supported as sinks."""
    return tuple(item.connector_type for item in _SINK_FIELD_REQUIREMENTS)


# ============================================================================
# Module State
# ============================================================================

_CONNECTOR_DIRECTION_PREFIXES: Mapping[str, str] = {
    DIRECTION_SOURCE: SOURCE_PREFIX,
    DIRECTION_SINK: SINK_PREFIX,
}
_CONNECTOR_DIRECTION_TYPE_KEYS: Mapping[str, str] = {
    DIRECTION_SOURCE: SOURCE_TYPE_KEY,
    DIRECTION_SINK: SINK_TYPE_KEY,
}
_OBJECT_STORE_CONNECTOR_KINDS = (
    CONNECTOR_S3,
    CONNECTOR_OSS,
    CONNECTOR_FTP,
    CONNECTOR_SFTP,
)
_SOURCE_FIELD_REQUIREMENTS = (
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_RDBMS,
        any_fields=(SOURCE_TABLE_KEY, RESOURCE_URI),
        issue_key=SOURCE_TABLE_KEY,
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_DUCKDB,
        any_fields=(SOURCE_TABLE_KEY, RESOURCE_URI),
        issue_key=SOURCE_TABLE_KEY,
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_KAFKA,
        any_fields=(SOURCE_PARAMS_KEY, SOURCE_URI_KEY),
        issue_key=SOURCE_PARAMS_KEY,
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_DOLPHINDB,
        required_fields=(RESOURCE_URI,),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_FILE,
        required_fields=(SOURCE_PATH_KEY, SOURCE_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_BINLOG,
        required_fields=(SOURCE_PATH_KEY, SOURCE_FORMAT_KEY, SOURCE_PK_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_MEMMAP,
        required_fields=(SOURCE_PATH_KEY,),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_REDIS,
        required_fields=(SOURCE_URI_KEY,),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_S3,
        required_fields=(SOURCE_URI_KEY, SOURCE_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_OSS,
        required_fields=(SOURCE_URI_KEY, SOURCE_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_FTP,
        required_fields=(SOURCE_URI_KEY, SOURCE_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_SFTP,
        required_fields=(SOURCE_URI_KEY, SOURCE_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_API,
        required_fields=(SOURCE_URL_KEY,),
    ),
)
_SINK_FIELD_REQUIREMENTS = (
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_RDBMS,
        required_fields=(SINK_TABLE_KEY,),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_DUCKDB,
        required_fields=(SINK_TABLE_KEY,),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_FILE,
        required_fields=(SINK_PATH_KEY, SINK_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_MEMMAP,
        required_fields=(SINK_PATH_KEY,),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_S3,
        required_fields=(SINK_URI_KEY, SINK_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_OSS,
        required_fields=(SINK_URI_KEY, SINK_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_FTP,
        required_fields=(SINK_URI_KEY, SINK_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_SFTP,
        required_fields=(SINK_URI_KEY, SINK_FORMAT_KEY),
    ),
    ConnectorFieldRequirement(
        connector_type=CONNECTOR_DOLPHINDB,
        required_fields=(SINK_TABLE_KEY,),
    ),
)
