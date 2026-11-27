"""Service test of the PostgreSQL connection factory: one round trip through a real server."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Mapping

from di_effect_adapters.database.backends.postgres import create_postgres_connection

# ============================================================================
# Tests
# ============================================================================


def test_postgres_round_trip(integration_stack: Mapping[str, str]) -> None:
    env = integration_stack
    dsn = (
        f"postgresql://{env['DI_EFFECT_IT_POSTGRES_USER']}:{env['DI_EFFECT_IT_POSTGRES_PASSWORD']}"
        f"@127.0.0.1:{env['DI_EFFECT_IT_POSTGRES_PORT']}/{env['DI_EFFECT_IT_POSTGRES_DB']}"
    )
    table = f"round_trip_{uuid.uuid4().hex}"

    writer = create_postgres_connection(dsn)
    try:
        with writer, writer.cursor() as cursor:
            cursor.execute(f"CREATE TABLE {table} (id integer PRIMARY KEY, note text NOT NULL)")
            cursor.execute(f"INSERT INTO {table} (id, note) VALUES (%s, %s)", (7, "written"))
    finally:
        writer.close()

    reader = create_postgres_connection(dsn)
    try:
        with reader, reader.cursor() as cursor:
            cursor.execute(f"SELECT id, note FROM {table}")
            rows = cursor.fetchall()
    finally:
        reader.close()

    assert rows == [(7, "written")]
