"""Live smoke test for DB/stream connectors (env-gated)."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Any
from typing import Optional

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap() -> None:
    """Internal helper for bootstrap."""
    if str(SCRIPT_ROOT) not in sys.path:
        sys.path.insert(0, str(SCRIPT_ROOT))
    from scripts._shared._bootstrap import configure_pycache_prefix
    from scripts._shared._script_utils import build_pythonpath
    from scripts._shared._script_utils import repo_root

    configure_pycache_prefix(SCRIPT_ROOT)
    root = repo_root()
    for path in build_pythonpath(root).split(os.pathsep):
        if path and path not in sys.path:
            sys.path.insert(0, path)


def _is_enabled() -> bool:
    """Return whether enabled."""
    value = os.getenv('DI_EFFECT_SMOKE_ENABLE', '')
    return value.lower() in ('1', 'true', 'yes', 'on')


def _optional_required(option, label: str) -> None:
    """Internal helper for optional required."""
    from di_effect_core.optional import optional_available

    if not optional_available(option):
        raise RuntimeError(f'missing optional dependency: {label}')


def _env(name: str) -> str:
    """Internal helper for env."""
    value = os.getenv(name, '')
    if not value:
        raise RuntimeError(f'{name} not set')
    return value


def _maybe_env(name: str) -> str:
    """Internal helper for maybe env."""
    return os.getenv(name, '')


def _safe_close(obj: Any) -> None:
    """Internal helper for safe close."""
    closer = getattr(obj, 'close', None)
    if callable(closer):
        closer()


def _check_postgres(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check postgres."""
    from di_effect_db.postgres import create_postgres_connection

    if not _maybe_env('DI_EFFECT_IT_POSTGRES_DSN'):
        return None
    try:
        _optional_required(optional('psycopg2-binary', import_path='psycopg2'), 'psycopg2')
        conn = create_postgres_connection(
            _env('DI_EFFECT_IT_POSTGRES_DSN'),
            connect_timeout=3,
        )
        _safe_close(conn)
    except safe_exceptions as exc:
        return f'postgres: {exc}'
    return None


def _check_mysql(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check mysql."""
    from di_effect_db.mysql import create_mysql_connection

    if not _maybe_env('DI_EFFECT_IT_MYSQL_HOST'):
        return None
    try:
        _optional_required(optional('pymysql'), 'pymysql')
        port_raw = _maybe_env('DI_EFFECT_IT_MYSQL_PORT')
        port = int(port_raw) if port_raw else 3306
        conn = create_mysql_connection(
            _env('DI_EFFECT_IT_MYSQL_HOST'),
            user=_maybe_env('DI_EFFECT_IT_MYSQL_USER') or None,
            password=_maybe_env('DI_EFFECT_IT_MYSQL_PASSWORD') or None,
            database=_maybe_env('DI_EFFECT_IT_MYSQL_DATABASE') or None,
            port=port,
            connect_timeout=3,
        )
        _safe_close(conn)
    except safe_exceptions as exc:
        return f'mysql: {exc}'
    return None


def _check_mssql(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check mssql."""
    from di_effect_db.mssql import create_mssql_connection

    if not _maybe_env('DI_EFFECT_IT_MSSQL_DSN'):
        return None
    try:
        _optional_required(optional('pyodbc'), 'pyodbc')
        conn = create_mssql_connection(_env('DI_EFFECT_IT_MSSQL_DSN'), timeout=3)
        _safe_close(conn)
    except safe_exceptions as exc:
        return f'mssql: {exc}'
    return None


def _check_redis(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check redis."""
    from di_effect_db.redis import create_redis_client

    if not _maybe_env('DI_EFFECT_IT_REDIS_URL'):
        return None
    try:
        _optional_required(optional('redis'), 'redis')
        client = create_redis_client(url=_env('DI_EFFECT_IT_REDIS_URL'), socket_timeout=2)
        _safe_close(client)
    except safe_exceptions as exc:
        return f'redis: {exc}'
    return None


def _check_kafka(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check kafka."""
    from di_effect_stream.kafka import create_kafka_consumer
    from di_effect_stream.kafka import create_kafka_producer

    if not _maybe_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP'):
        return None
    try:
        _optional_required(optional('kafka-python', import_path='kafka'), 'kafka-python')
        consumer = create_kafka_consumer(
            ['events'],
            bootstrap_servers=_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP'),
            group_id='di-effect-smoke',
            api_version_auto_timeout_ms=1000,
            request_timeout_ms=1000,
            consumer_timeout_ms=1000,
            max_poll_records=1,
        )
        producer = create_kafka_producer(
            bootstrap_servers=_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP'),
            request_timeout_ms=1000,
        )
        _safe_close(consumer)
        _safe_close(producer)
    except safe_exceptions as exc:
        return f'kafka: {exc}'
    return None


def _check_rabbitmq(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check rabbitmq."""
    from di_effect_stream.rabbitmq import create_rabbitmq_connection

    if not _maybe_env('DI_EFFECT_IT_RABBITMQ_URL'):
        return None
    try:
        _optional_required(optional('pika'), 'pika')
        connection = create_rabbitmq_connection(_env('DI_EFFECT_IT_RABBITMQ_URL'))
        _safe_close(connection)
    except safe_exceptions as exc:
        return f'rabbitmq: {exc}'
    return None


def _check_dolphindb(optional, safe_exceptions) -> Optional[str]:
    """Internal helper for check dolphindb."""
    from di_effect_db.dolphindb.client import create_dolphindb_session

    if not _maybe_env('DI_EFFECT_IT_DOLPHINDB_URL'):
        return None
    try:
        _optional_required(optional('dolphindb'), 'dolphindb')
        session = create_dolphindb_session(
            _env('DI_EFFECT_IT_DOLPHINDB_URL'),
            user=_maybe_env('DI_EFFECT_IT_DOLPHINDB_USER') or None,
            password=_maybe_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD') or None,
        )
        _safe_close(session)
    except safe_exceptions as exc:
        return f'dolphindb: {exc}'
    return None


def main() -> int:
    _bootstrap()
    from di_effect_core.optional import optional
    from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS

    if not _is_enabled():
        print('DI_EFFECT_SMOKE_ENABLE not set; skipping connector smoke.')
        return 0

    checks = (
        _check_postgres,
        _check_mysql,
        _check_mssql,
        _check_redis,
        _check_kafka,
        _check_rabbitmq,
        _check_dolphindb,
    )
    errors = []
    for check in checks:
        error = check(optional, DEFAULT_SAFE_EXCEPTIONS)
        if error:
            errors.append(error)

    if errors:
        for error in errors:
            print(f'error: {error}')
        return 1

    print('connector smoke completed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
