"""IO wiring for the quant daily factor pipeline."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.connectors.registration.database.rdbms.register import register_rdbms_io
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager
from examples._runtime.io import build_io_manager
from examples.data_platform._runtime._artifact_io import write_json
from examples.data_platform.quant._daily_factor_pipeline.dolphindb import _write_dolphindb
from examples.data_platform.quant._daily_factor_pipeline.mysql import _MySQLExecutor
from examples.data_platform.quant._daily_factor_pipeline.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _build_io_manager(
    *,
    mysql_conn: object,
    ddb_session: object,
    base_dir: Path,
    ddb_enabled: bool,
) -> IOManager:
    """Build io manager."""

    def _write_dolphin(meta: Mapping[str, object], rows: list[Row]) -> int:
        mode = str(meta.get("sink.mode") or "").lower()
        if not ddb_enabled or ddb_session is None or mode == "defer":
            path = base_dir / f"{meta.get('sink.table', 'ddb')}.json"
            write_json(path, rows)
            return len(rows)
        return _write_dolphindb(
            meta,
            rows,
            session=ddb_session,
            table_name=str(meta.get("sink.table")),
            database=str(meta.get("sink.database")),
        )

    executor = _MySQLExecutor(mysql_conn) if mysql_conn is not None else None
    return build_io_manager(
        lambda manager: register_rdbms_io(manager, executor=executor),
        register_file_io,
        lambda manager: register_dolphindb_io(manager, writer=_write_dolphin),
    )
