"""Service test of the MySQL connection factory: one round trip through a real server."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Mapping

from di_effect_adapters.database.backends.mysql import create_mysql_connection

# ============================================================================
# Private Helpers
# ============================================================================


def _connect(env: Mapping[str, str]) -> object:
    """Connect to the stack's MySQL as its application user."""
    return create_mysql_connection(
        env["DI_EFFECT_IT_MYSQL_HOST"],
        user=env["DI_EFFECT_IT_MYSQL_USER"],
        password=env["DI_EFFECT_IT_MYSQL_PASSWORD"],
        database=env["DI_EFFECT_IT_MYSQL_DATABASE"],
        port=int(env["DI_EFFECT_IT_MYSQL_PORT"]),
        autocommit=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_mysql_round_trip(integration_stack: Mapping[str, str]) -> None:
    table = f"round_trip_{uuid.uuid4().hex}"

    writer = _connect(integration_stack)
    try:
        with writer.cursor() as cursor:
            cursor.execute(f"CREATE TABLE {table} (id INT PRIMARY KEY, note VARCHAR(32) NOT NULL)")
            cursor.execute(f"INSERT INTO {table} (id, note) VALUES (%s, %s)", (7, "written"))
    finally:
        writer.close()

    reader = _connect(integration_stack)
    try:
        with reader.cursor() as cursor:
            cursor.execute(f"SELECT id, note FROM {table}")
            rows = cursor.fetchall()
    finally:
        reader.close()

    assert rows == ((7, "written"),)
