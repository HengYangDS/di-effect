"""Service test of the DolphinDB session factory: one round trip through a real server."""

# ============================================================================
# Imports
# ============================================================================

import uuid
from collections.abc import Mapping

from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session

# ============================================================================
# Private Helpers
# ============================================================================


def _connect(env: Mapping[str, str]) -> object:
    """Connect to the stack's DolphinDB as the administrator its image ships."""
    return create_dolphindb_session(
        f"127.0.0.1:{env['DI_EFFECT_IT_DOLPHINDB_PORT']}",
        user=env["DI_EFFECT_IT_DOLPHINDB_USER"],
        password=env["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
    )


# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_round_trip(integration_stack: Mapping[str, str]) -> None:
    table = f"round_trip_{uuid.uuid4().hex}"

    writer = _connect(integration_stack)
    try:
        writer.run(f"share table(1:0, `id`note, [INT, STRING]) as {table}")
        writer.run(f"insert into {table} values (7, `written)")
    finally:
        writer.close()

    reader = _connect(integration_stack)
    try:
        rows = reader.run(f"select id, note from {table}").to_dict("records")
        reader.run(f"undef(`{table}, SHARED)")
    finally:
        reader.close()

    assert rows == [{"id": 7, "note": "written"}]
