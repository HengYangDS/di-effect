"""MySQL integration bootstrap command.

Responsibility: bootstrap local integration MySQL database and service accounts from env vars.
Usage: invoke through ``di-effect tools integration mysql bootstrap`` from the integration compose stack.
Boundary: MySQL integration account/bootstrap only; stack lifecycle remains under ``di-effect tools stacks``.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from typing import Iterable
from typing import Optional
from typing import Sequence
from typing import cast

from typing_extensions import Protocol

from di_effect_adapters.database.backends.mysql import create_mysql_connection
from di_effect_adapters.database.backends.mysql import mysql_connection_error_types
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_float
from di_effect_stdlib.config.env import get_env_int
from di_effect_stdlib.config.env import require_env
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.parsing.no_arguments import parse_no_argument_cli_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.tools.runtime.container.packages import ensure_python_packages

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_RETRIES = 30
_DEFAULT_SLEEP_SECONDS = 2.0

# ============================================================================
# Private Helpers
# ============================================================================


class _MySqlCursor(Protocol):
    """Minimal cursor shape used by the MySQL bootstrap routine."""

    def __enter__(self) -> '_MySqlCursor':
        """Enter cursor context."""
        ...

    def __exit__(self, *exc: object) -> object:
        """Exit cursor context."""
        ...

    def execute(self, operation: str) -> object:
        """Execute one SQL statement."""
        ...


class _MySqlConnection(Protocol):
    """Minimal connection shape used by the MySQL bootstrap routine."""

    def cursor(self) -> _MySqlCursor:
        """Open one cursor."""
        ...

    def close(self) -> object:
        """Close the connection."""
        ...


def _bootstrap_mysql() -> int:
    host = str(require_env('MYSQL_HOST'))
    root_password = str(require_env('MYSQL_ROOT_PASSWORD'))
    database = str(require_env('MYSQL_DATABASE'))
    user = str(require_env('MYSQL_USER'))
    password = str(require_env('MYSQL_PASSWORD'))
    port = get_env_int('MYSQL_PORT', default=3306)
    bootstrap_users = tuple(_parse_csv(str(get_env('MYSQL_BOOTSTRAP_USERS', default=''))))
    retries = get_env_int('MYSQL_BOOTSTRAP_RETRIES', default=_DEFAULT_RETRIES)
    sleep_seconds = get_env_float('MYSQL_BOOTSTRAP_SLEEP', default=_DEFAULT_SLEEP_SECONDS)

    connection = _wait_for_mysql(
        host=host,
        port=port,
        root_password=root_password,
        retries=retries,
        sleep_seconds=sleep_seconds,
    )
    if connection is None:
        emit_line('MySQL not ready after retries.', file=sys.stderr)
        return 1
    try:
        _bootstrap_database_and_users(
            connection,
            database=database,
            primary_user=user,
            password=password,
            bootstrap_users=bootstrap_users,
        )
    finally:
        connection.close()
    emit_line('MySQL integration users bootstrapped.')
    return 0


def _wait_for_mysql(
    *,
    host: str,
    port: int,
    root_password: str,
    retries: int,
    sleep_seconds: float,
) -> Optional[_MySqlConnection]:
    connection_errors = mysql_connection_error_types()
    for attempt in range(1, retries + 1):
        try:
            return _mysql_connection(
                create_mysql_connection(
                    host=host,
                    port=port,
                    user='root',
                    password=root_password,
                    autocommit=True,
                )
            )
        except connection_errors:
            if attempt >= retries:
                return None
            time.sleep(sleep_seconds)
    return None


def _mysql_connection(value: object) -> _MySqlConnection:
    cursor = getattr(value, 'cursor', None)
    close = getattr(value, 'close', None)
    if not callable(cursor) or not callable(close):
        raise TypeError('MySQL connection does not expose cursor/close methods')
    return cast(_MySqlConnection, value)


def _bootstrap_database_and_users(
    connection: _MySqlConnection,
    *,
    database: str,
    primary_user: str,
    password: str,
    bootstrap_users: Sequence[str],
) -> None:
    users = tuple(collect_text_tokens((primary_user, *bootstrap_users)))
    db_identifier = _quote_identifier(database)
    with connection.cursor() as cursor:
        cursor.execute(f'CREATE DATABASE IF NOT EXISTS {db_identifier}')
        for username in users:
            user_literal = _quote_literal(username)
            password_literal = _quote_literal(password)
            cursor.execute(
                f"CREATE USER IF NOT EXISTS {user_literal}@'%' IDENTIFIED BY {password_literal}"
            )
            cursor.execute(f"ALTER USER {user_literal}@'%' IDENTIFIED BY {password_literal}")
            cursor.execute(f"GRANT ALL PRIVILEGES ON {db_identifier}.* TO {user_literal}@'%'")
        cursor.execute('FLUSH PRIVILEGES')


def _parse_csv(raw: str) -> Iterable[str]:
    for item in str(raw or '').split(','):
        value = item.strip()
        if value:
            yield value


def _quote_identifier(value: str) -> str:
    return '`{}`'.format(str(value).replace('`', '``'))


def _quote_literal(value: str) -> str:
    return "'{}'".format(str(value).replace('\\', '\\\\').replace("'", "''"))


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.integration.mysql.bootstrap'),
) -> int:
    """Bootstrap integration MySQL database and service accounts."""
    parsed = parse_no_argument_cli_args(sys.argv[1:] if argv is None else argv)
    if parsed.help_requested:
        emit_line(f'Usage: {command_name}\n\nBootstrap integration MySQL service accounts.')
        return 0
    if parsed.error:
        emit_line(parsed.error, file=sys.stderr)
        return 2
    ensure_python_packages(('pymysql>=1.0.0',), env={}, required_modules=('pymysql',))
    return _bootstrap_mysql()
