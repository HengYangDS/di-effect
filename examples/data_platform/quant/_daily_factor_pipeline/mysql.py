"""MySQL helpers for the quant daily factor example.

Responsibility: MySQL connections, seeding, and IO normalization.
Usage: Imported by pipeline, orchestration, and tests.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from datetime import datetime

from di_effect_adapters.database.backends.mysql import create_mysql_connection
from di_effect_adapters.database.backends.mysql import mysql_connection_error_types
from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_delete_all_sql
from di_effect_adapters.database.sql.builders.statements import build_replace_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.execution.loading import read_sql_file
from di_effect_stdlib.config.env import get_env
from examples.data_platform.quant._daily_factor_pipeline.artifacts.snapshot import _apply_overwrites
from examples.data_platform.quant._daily_factor_pipeline.artifacts.snapshot import _build_snapshot
from examples.data_platform.quant._daily_factor_pipeline.artifacts.snapshot import _build_symbols
from examples.data_platform.quant._daily_factor_pipeline.constants import ENV_REQUIRED_MYSQL
from examples.data_platform.quant._daily_factor_pipeline.constants import INTEGRATION_COMPOSE_REL
from examples.data_platform.quant._daily_factor_pipeline.constants import INTEGRATION_STACK_UP
from examples.data_platform.quant._daily_factor_pipeline.runtime import _ensure_integration_env
from examples.data_platform.quant._daily_factor_pipeline.runtime import _trade_date
from examples.data_platform.quant._daily_factor_pipeline.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _connect_mysql_from_env() -> object:
    """Connect MySQL from env."""
    _ensure_integration_env(ENV_REQUIRED_MYSQL)
    host = get_env("DI_EFFECT_IT_MYSQL_HOST")
    if not host:
        raise RuntimeError("DI_EFFECT_IT_MYSQL_HOST is required")
    user = get_env("DI_EFFECT_IT_MYSQL_USER")
    password = get_env("DI_EFFECT_IT_MYSQL_PASSWORD")
    database = get_env("DI_EFFECT_IT_MYSQL_DATABASE")
    port_raw = get_env("DI_EFFECT_IT_MYSQL_PORT")
    port = int(port_raw) if port_raw else 3306
    # The driver reports an unreachable or refusing server with its own error type.
    failures = (
        ImportError,
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
        *mysql_connection_error_types(),
    )
    try:
        return create_mysql_connection(
            host,
            user=user,
            password=password,
            database=database,
            port=port,
            autocommit=True,
        )
    except failures as exc:
        target_user = user or "<unset>"
        target_db = database or "<unset>"
        target = f"{target_user}@{host}:{port}/{target_db}"
        raise RuntimeError(
            f"MySQL connection failed (target={target}). Start the integration stack "
            f"({INTEGRATION_COMPOSE_REL}) from the repository root with `{INTEGRATION_STACK_UP}`, "
            "or point DI_EFFECT_IT_MYSQL_HOST, DI_EFFECT_IT_MYSQL_PORT, DI_EFFECT_IT_MYSQL_USER, "
            "DI_EFFECT_IT_MYSQL_PASSWORD and DI_EFFECT_IT_MYSQL_DATABASE at a reachable server."
        ) from exc


def _ensure_mysql_table(conn: object, table: str) -> None:
    """Ensure mysql table."""
    cursor = conn.cursor()
    cursor.execute(
        build_create_table_sql(
            table,
            [
                ("trade_date", "DATE NOT NULL"),
                ("symbol", "VARCHAR(16) NOT NULL"),
                ("open", "DOUBLE"),
                ("close", "DOUBLE"),
                ("volume", "BIGINT"),
                ("updated_at", "DATETIME NOT NULL"),
                ("note", "VARCHAR(64)"),
            ],
            if_not_exists=True,
            primary_key=["trade_date", "symbol"],
        )
    )
    cursor.close()


def _clear_mysql_table(conn: object, table: str) -> None:
    """Return clear MySQL table."""
    cursor = conn.cursor()
    cursor.execute(build_delete_all_sql(table))
    cursor.close()


def _replace_mysql_rows(conn: object, table: str, rows: Iterable[Row]) -> None:
    """Replace MySQL rows."""
    cursor = conn.cursor()
    sql = build_replace_sql(
        table,
        ["trade_date", "symbol", "open", "close", "volume", "updated_at", "note"],
        placeholder_style="format",
    )
    payload = [
        (
            row["trade_date"],
            row["symbol"],
            float(row["open"]),
            float(row["close"]),
            int(row["volume"]),
            row["updated_at"].replace("T", " "),
            row.get("note"),
        )
        for row in rows
    ]
    cursor.executemany(sql, payload)
    cursor.close()


def _read_mysql_rows(conn: object, table: str) -> list[Row]:
    """Read MySQL rows."""
    cursor = conn.cursor()
    cursor.execute(
        build_select_sql(
            table,
            ["trade_date", "symbol", "open", "close", "volume", "updated_at", "note"],
            order_by=["symbol"],
        )
    )
    columns = [col[0] for col in cursor.description]
    rows = [dict(zip(columns, item, strict=True)) for item in cursor.fetchall()]
    cursor.close()
    return _normalize_mysql_snapshot_rows(rows)


def _seed_mysql_snapshots(
    conn: object, table: str, base_date: datetime
) -> tuple[list[Row], list[Row]]:
    """Seed MySQL snapshots."""
    trade_date = _trade_date(base_date)
    symbols = _build_symbols()
    day1 = _build_snapshot(trade_date, symbols, seed=2026)
    _ensure_mysql_table(conn, table)
    _clear_mysql_table(conn, table)
    _replace_mysql_rows(conn, table, day1)
    prev_rows = _read_mysql_rows(conn, table)
    day2 = _apply_overwrites(prev_rows, seed=2027)
    _replace_mysql_rows(conn, table, day2)
    curr_rows = _read_mysql_rows(conn, table)
    return prev_rows, curr_rows


def _normalize_mysql_snapshot_rows(rows: Iterable[Mapping[str, object]]) -> list[Row]:
    """Normalize mysql snapshot rows."""
    return [
        {
            "trade_date": str(row["trade_date"]),
            "symbol": str(row["symbol"]),
            "open": float(row["open"]),
            "close": float(row["close"]),
            "volume": int(row["volume"]),
            "updated_at": str(row["updated_at"]).replace(" ", "T"),
            "note": row.get("note"),
        }
        for row in rows
    ]


def _maybe_normalize_mysql_rows(rows: list[Row]) -> list[Row]:
    """Return maybe normalize MySQL rows."""
    if not rows:
        return rows
    required = ("trade_date", "symbol", "open", "close", "volume", "updated_at")
    if all(key in rows[0] for key in required):
        return _normalize_mysql_snapshot_rows(rows)
    return rows


class _MySQLExecutor:
    """Private My S Q L Executor."""

    def __init__(self, conn: object) -> None:
        self._conn = conn

    def _normalize_params(self, params: Mapping[str, object]) -> Mapping[str, object] | None:
        """Normalize params."""
        return dict(params) if params else None

    def fetch_sql(self, sql: str, params: Mapping[str, object]) -> list[Row]:
        """Execute one SQL read and normalize the returned snapshot rows."""
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, self._normalize_params(params))
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
            return _maybe_normalize_mysql_rows(rows)
        finally:
            cursor.close()

    def execute_sql(self, sql: str, params: Mapping[str, object]) -> int:
        """Execute one SQL write statement and commit when the connection supports it."""
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, self._normalize_params(params))
            committer = getattr(self._conn, "commit", None)
            if callable(committer):
                committer()
            return cursor.rowcount
        finally:
            cursor.close()

    def fetch_path(self, path: str, params: Mapping[str, object]) -> list[Row]:
        """Load one SQL file from disk and execute it as a read query."""
        return self.fetch_sql(read_sql_file(path), params)

    def execute_path(self, path: str, params: Mapping[str, object]) -> int:
        """Load one SQL file from disk and execute it as a write query."""
        return self.execute_sql(read_sql_file(path), params)
