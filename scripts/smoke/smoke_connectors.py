"""Live smoke test for DB/stream connectors (env-gated)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import require_env
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_sys_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _is_enabled() -> bool:
    """Return whether enabled."""
    return get_env_bool('DI_EFFECT_SMOKE_ENABLE', default=False)


def _optional_required(option, label: str) -> None:
    """Return optional required."""
    from di_effect_core.optional import optional_available

    if not optional_available(option):
        raise RuntimeError(f'missing optional dependency: {label}')


def _maybe_env(name: str) -> str:
    """Return maybe env."""
    value = get_env(name, default='')
    return value if isinstance(value, str) else ''


def _safe_close(obj: Any) -> None:
    """Return safe close."""
    closer = getattr(obj, 'close', None)
    if callable(closer):
        closer()


def _check_postgres(optional, safe_exceptions) -> Optional[str]:
    """Return check postgres."""
    from di_effect_adapters.db.postgres import create_postgres_connection

    if not _maybe_env('DI_EFFECT_IT_POSTGRES_DSN'):
        return None
    try:
        _optional_required(optional('psycopg2-binary', import_path='psycopg2'), 'psycopg2')
        conn = create_postgres_connection(
            require_env('DI_EFFECT_IT_POSTGRES_DSN'),
            connect_timeout=3,
        )
        _safe_close(conn)
    except safe_exceptions as exc:
        return f'postgres: {exc}'
    return None


def _check_mysql(optional, safe_exceptions) -> Optional[str]:
    """Return check MySQL."""
    from di_effect_adapters.db.mysql import create_mysql_connection

    if not _maybe_env('DI_EFFECT_IT_MYSQL_HOST'):
        return None
    try:
        _optional_required(optional('pymysql'), 'pymysql')
        port_raw = _maybe_env('DI_EFFECT_IT_MYSQL_PORT')
        port = int(port_raw) if port_raw else 3306
        conn = create_mysql_connection(
            require_env('DI_EFFECT_IT_MYSQL_HOST'),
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
    """Return check mssql."""
    from di_effect_adapters.db.mssql import create_mssql_connection

    if not _maybe_env('DI_EFFECT_IT_MSSQL_DSN'):
        return None
    try:
        _optional_required(optional('pyodbc'), 'pyodbc')
        conn = create_mssql_connection(require_env('DI_EFFECT_IT_MSSQL_DSN'), timeout=3)
        _safe_close(conn)
    except safe_exceptions as exc:
        return f'mssql: {exc}'
    return None


def _check_redis(optional, safe_exceptions) -> Optional[str]:
    """Return check redis."""
    from di_effect_adapters.db.redis import create_redis_client

    if not _maybe_env('DI_EFFECT_IT_REDIS_URL'):
        return None
    try:
        _optional_required(optional('redis'), 'redis')
        client = create_redis_client(url=require_env('DI_EFFECT_IT_REDIS_URL'), socket_timeout=2)
        _safe_close(client)
    except safe_exceptions as exc:
        return f'redis: {exc}'
    return None


def _check_kafka(optional, safe_exceptions) -> Optional[str]:
    """Return check kafka."""
    from di_effect_orchestration.streaming.kafka import create_kafka_consumer
    from di_effect_orchestration.streaming.kafka import create_kafka_producer

    if not _maybe_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP'):
        return None
    try:
        _optional_required(optional('kafka-python', import_path='kafka'), 'kafka-python')
        consumer = create_kafka_consumer(
            ['events'],
            bootstrap_servers=require_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP'),
            group_id='di-effect-smoke',
            api_version_auto_timeout_ms=1000,
            request_timeout_ms=1000,
            consumer_timeout_ms=1000,
            max_poll_records=1,
        )
        producer = create_kafka_producer(
            bootstrap_servers=require_env('DI_EFFECT_IT_KAFKA_BOOTSTRAP'),
            request_timeout_ms=1000,
        )
        _safe_close(consumer)
        _safe_close(producer)
    except safe_exceptions as exc:
        return f'kafka: {exc}'
    return None


def _check_rabbitmq(optional, safe_exceptions) -> Optional[str]:
    """Return check rabbitmq."""
    from di_effect_orchestration.streaming.rabbitmq import create_rabbitmq_connection

    if not _maybe_env('DI_EFFECT_IT_RABBITMQ_URL'):
        return None
    try:
        _optional_required(optional('pika'), 'pika')
        connection = create_rabbitmq_connection(require_env('DI_EFFECT_IT_RABBITMQ_URL'))
        _safe_close(connection)
    except safe_exceptions as exc:
        return f'rabbitmq: {exc}'
    return None


def _check_dolphindb(optional, safe_exceptions) -> Optional[str]:
    """Return check dolphindb."""
    from di_effect_adapters.db.dolphindb.client import create_dolphindb_session

    if not _maybe_env('DI_EFFECT_IT_DOLPHINDB_URL'):
        return None
    try:
        _optional_required(optional('dolphindb'), 'dolphindb')
        session = create_dolphindb_session(
            require_env('DI_EFFECT_IT_DOLPHINDB_URL'),
            user=_maybe_env('DI_EFFECT_IT_DOLPHINDB_USER') or None,
            password=_maybe_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD') or None,
        )
        _safe_close(session)
    except safe_exceptions as exc:
        return f'dolphindb: {exc}'
    return None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    apply_sys_path(SCRIPT_ROOT)
    from di_effect_core.optional import optional
    from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS

    if not _is_enabled():
        emit_line('DI_EFFECT_SMOKE_ENABLE not set; skipping connector smoke.')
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
            emit_line(f'error: {error}')
        return 1

    emit_line('connector smoke completed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
