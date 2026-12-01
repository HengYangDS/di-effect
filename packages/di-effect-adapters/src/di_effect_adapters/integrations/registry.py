"""Canonical adapter integration registry.

Responsibility: hold DB, cache, messaging, object-store, file-transfer, HTTP and filesystem SDK
facts for adapter surfaces.
Usage: import from adapter optional probes, pyproject drift tests, and data-platform docs.
Boundary: static dependency metadata only; no driver imports, connections, or IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import frozen

from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

DEPENDENCY_ADBC_DRIVER_MANAGER = "adbc-driver-manager"
DEPENDENCY_ADBC_DRIVER_POSTGRESQL = "adbc-driver-postgresql"
DEPENDENCY_ADBC_DRIVER_SQLITE = "adbc-driver-sqlite"
DEPENDENCY_BOTO3 = "boto3"
DEPENDENCY_DOLPHINDB = "dolphindb"
DEPENDENCY_DUCKDB = "duckdb"
DEPENDENCY_FSSPEC = "fsspec"
DEPENDENCY_HTTPX = "httpx"
DEPENDENCY_KAFKA = "kafka"
DEPENDENCY_MSSQL = "mssql"
DEPENDENCY_MYSQL = "mysql"
DEPENDENCY_OSS = "oss"
DEPENDENCY_PANDAS = "pandas"
DEPENDENCY_POSTGRES = "postgres"
DEPENDENCY_RABBITMQ = "rabbitmq"
DEPENDENCY_REDIS = "redis"
DEPENDENCY_REDIS_ASYNCIO = "redis-asyncio"
DEPENDENCY_SFTP = "sftp"
DEPENDENCY_SQLALCHEMY = "sqlalchemy"
INTEGRATION_KIND_CACHE = "cache"
INTEGRATION_KIND_DATABASE = "database"
INTEGRATION_KIND_MESSAGING = "messaging"
INTEGRATION_KIND_NETWORK = "network"
INTEGRATION_KIND_STORAGE = "storage"

# ============================================================================
# Public API
# ============================================================================


@frozen
class AdapterDependency:
    """Adapter optional dependency facts."""

    dependency_id: str
    kind: str
    package: OptionalDependencyDescriptor
    capabilities: tuple[str, ...]


def dependency_ids() -> tuple[str, ...]:
    """Return canonical adapter dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> AdapterDependency:
    """Return one adapter dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field="dependency")


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field="dependency")


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, AdapterDependency] = {
    DEPENDENCY_KAFKA: AdapterDependency(
        dependency_id=DEPENDENCY_KAFKA,
        kind=INTEGRATION_KIND_MESSAGING,
        package=ecosystem_optional_dependency_descriptor(
            "kafka-python",
            dependency_id=DEPENDENCY_KAFKA,
            optional_extra=DEPENDENCY_KAFKA,
        ),
        capabilities=("event.publish", "topic.consumer", "topic.producer"),
    ),
    DEPENDENCY_BOTO3: AdapterDependency(
        dependency_id=DEPENDENCY_BOTO3,
        kind=INTEGRATION_KIND_STORAGE,
        package=ecosystem_optional_dependency_descriptor(
            "boto3",
            dependency_id=DEPENDENCY_BOTO3,
            optional_extra=DEPENDENCY_BOTO3,
        ),
        capabilities=("s3.client", "aws.session", "object-store.read-write"),
    ),
    DEPENDENCY_DOLPHINDB: AdapterDependency(
        dependency_id=DEPENDENCY_DOLPHINDB,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "dolphindb",
            dependency_id=DEPENDENCY_DOLPHINDB,
            optional_extra=DEPENDENCY_DOLPHINDB,
        ),
        capabilities=("timeseries.session", "script.execute", "dfs.table"),
    ),
    DEPENDENCY_DUCKDB: AdapterDependency(
        dependency_id=DEPENDENCY_DUCKDB,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "duckdb",
            dependency_id=DEPENDENCY_DUCKDB,
            optional_extra=DEPENDENCY_DUCKDB,
        ),
        capabilities=("embedded.olap", "sql.execute", "parquet.query"),
    ),
    DEPENDENCY_ADBC_DRIVER_MANAGER: AdapterDependency(
        dependency_id=DEPENDENCY_ADBC_DRIVER_MANAGER,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "adbc-driver-manager",
            dependency_id=DEPENDENCY_ADBC_DRIVER_MANAGER,
            optional_extra="adbc",
        ),
        capabilities=("arrow.dbapi", "sql.execute"),
    ),
    DEPENDENCY_ADBC_DRIVER_POSTGRESQL: AdapterDependency(
        dependency_id=DEPENDENCY_ADBC_DRIVER_POSTGRESQL,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "adbc-driver-postgresql",
            dependency_id=DEPENDENCY_ADBC_DRIVER_POSTGRESQL,
            optional_extra="adbc",
        ),
        capabilities=("arrow.postgres", "sql.execute"),
    ),
    DEPENDENCY_ADBC_DRIVER_SQLITE: AdapterDependency(
        dependency_id=DEPENDENCY_ADBC_DRIVER_SQLITE,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "adbc-driver-sqlite",
            dependency_id=DEPENDENCY_ADBC_DRIVER_SQLITE,
            optional_extra="adbc",
        ),
        capabilities=("arrow.sqlite", "sql.execute"),
    ),
    DEPENDENCY_SQLALCHEMY: AdapterDependency(
        dependency_id=DEPENDENCY_SQLALCHEMY,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "sqlalchemy",
            dependency_id=DEPENDENCY_SQLALCHEMY,
            optional_extra=DEPENDENCY_SQLALCHEMY,
        ),
        capabilities=("engine.create", "sessionmaker", "sql.text"),
    ),
    DEPENDENCY_MSSQL: AdapterDependency(
        dependency_id=DEPENDENCY_MSSQL,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "pyodbc",
            dependency_id=DEPENDENCY_MSSQL,
            optional_extra=DEPENDENCY_MSSQL,
        ),
        capabilities=("mssql.connect", "odbc.pool"),
    ),
    DEPENDENCY_MYSQL: AdapterDependency(
        dependency_id=DEPENDENCY_MYSQL,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "pymysql",
            dependency_id=DEPENDENCY_MYSQL,
            optional_extra=DEPENDENCY_MYSQL,
        ),
        capabilities=("mysql.connect", "connection.errors"),
    ),
    DEPENDENCY_OSS: AdapterDependency(
        dependency_id=DEPENDENCY_OSS,
        kind=INTEGRATION_KIND_STORAGE,
        package=ecosystem_optional_dependency_descriptor(
            "oss2",
            dependency_id=DEPENDENCY_OSS,
            optional_extra=DEPENDENCY_OSS,
        ),
        capabilities=("oss.bucket", "object-store.read-write"),
    ),
    # The DolphinDB runner turns row mappings into a DataFrame, which the client uploads as a table.
    DEPENDENCY_PANDAS: AdapterDependency(
        dependency_id=DEPENDENCY_PANDAS,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "pandas",
            dependency_id=DEPENDENCY_PANDAS,
            optional_extra=DEPENDENCY_DOLPHINDB,
        ),
        capabilities=("dataframe.table",),
    ),
    DEPENDENCY_POSTGRES: AdapterDependency(
        dependency_id=DEPENDENCY_POSTGRES,
        kind=INTEGRATION_KIND_DATABASE,
        package=ecosystem_optional_dependency_descriptor(
            "psycopg2-binary",
            dependency_id=DEPENDENCY_POSTGRES,
            optional_extra=DEPENDENCY_POSTGRES,
        ),
        capabilities=("postgres.connect", "event-store.append", "connection.pool"),
    ),
    DEPENDENCY_RABBITMQ: AdapterDependency(
        dependency_id=DEPENDENCY_RABBITMQ,
        kind=INTEGRATION_KIND_MESSAGING,
        package=ecosystem_optional_dependency_descriptor(
            "pika",
            dependency_id=DEPENDENCY_RABBITMQ,
            optional_extra=DEPENDENCY_RABBITMQ,
        ),
        capabilities=("message.bus", "stream.connection"),
    ),
    DEPENDENCY_REDIS: AdapterDependency(
        dependency_id=DEPENDENCY_REDIS,
        kind=INTEGRATION_KIND_CACHE,
        package=ecosystem_optional_dependency_descriptor(
            "redis",
            dependency_id=DEPENDENCY_REDIS,
            optional_extra=DEPENDENCY_REDIS,
        ),
        capabilities=("cache.l2", "checkpoint.store", "key.scan"),
    ),
    DEPENDENCY_REDIS_ASYNCIO: AdapterDependency(
        dependency_id=DEPENDENCY_REDIS_ASYNCIO,
        kind=INTEGRATION_KIND_CACHE,
        package=ecosystem_optional_dependency_descriptor(
            "redis",
            dependency_id=DEPENDENCY_REDIS_ASYNCIO,
            import_path="redis.asyncio",
            optional_extra=DEPENDENCY_REDIS,
        ),
        capabilities=("cache.async", "cache.l2"),
    ),
    DEPENDENCY_SFTP: AdapterDependency(
        dependency_id=DEPENDENCY_SFTP,
        kind=INTEGRATION_KIND_STORAGE,
        package=ecosystem_optional_dependency_descriptor(
            "paramiko",
            dependency_id=DEPENDENCY_SFTP,
            optional_extra=DEPENDENCY_SFTP,
        ),
        capabilities=("sftp.read", "sftp.write", "secure.vendor-drop"),
    ),
    DEPENDENCY_HTTPX: AdapterDependency(
        dependency_id=DEPENDENCY_HTTPX,
        kind=INTEGRATION_KIND_NETWORK,
        package=ecosystem_optional_dependency_descriptor(
            "httpx",
            dependency_id=DEPENDENCY_HTTPX,
            optional_extra=DEPENDENCY_HTTPX,
        ),
        capabilities=("http.request", "http.response", "api.ingress"),
    ),
    DEPENDENCY_FSSPEC: AdapterDependency(
        dependency_id=DEPENDENCY_FSSPEC,
        kind=INTEGRATION_KIND_STORAGE,
        package=ecosystem_optional_dependency_descriptor(
            "fsspec",
            dependency_id=DEPENDENCY_FSSPEC,
            optional_extra=DEPENDENCY_FSSPEC,
        ),
        capabilities=("filesystem.open", "object-store.protocol"),
    ),
}
