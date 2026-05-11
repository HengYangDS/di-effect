"""IO helpers for the CDC-to-PIT example."""

# ============================================================================
# Imports
# ============================================================================

import json
import sqlite3
from typing import List
from typing import Mapping

from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager
from examples._runtime.io import build_io_manager
from examples.cdc_and_pit._cdc_to_pit.types import Event
from examples.solutions.data_platform._shared._artifact_io import require
from examples.solutions.data_platform._shared._artifact_io import resolve_db_path

# ============================================================================
# Private Helpers
# ============================================================================


def _read_rdbms_cdc(meta: Mapping[str, object]) -> List[Event]:
    """Read rdbms cdc."""
    db_path = resolve_db_path(meta, 'source')
    table = str(require(meta, 'source.table'))
    sql_text = build_select_sql(table, ['*'])
    events: List[Event] = []
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(sql_text)
        rows = cursor.fetchall()
    for row in rows:
        payload = row['payload']
        after = json.loads(payload) if payload else None
        events.append(
            {
                'pk': row['pk'],
                'op': row['op'],
                'source_ts': row['source_ts'],
                'source_seq': row['source_seq'],
                'ingest_ts': row['ingest_ts'],
                'payload': after,
            }
        )
    return events


def _build_io_manager() -> IOManager:
    """Build io manager."""
    return build_io_manager(
        lambda manager: manager.register_source('rdbms', _read_rdbms_cdc),
        register_dolphindb_io,
        register_file_io,
    )
