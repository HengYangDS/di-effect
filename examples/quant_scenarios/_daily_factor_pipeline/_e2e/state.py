"""E2E state helpers for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_compat.attrs import mutable
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime import RunContext
from examples.quant_scenarios._daily_factor_pipeline.constants import CHECKPOINT_KEY
from examples.quant_scenarios._daily_factor_pipeline.constants import TABLE_NAME
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _connect_dolphindb_from_env
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _ddb_env_config
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _reset_dolphindb_tables
from examples.quant_scenarios._daily_factor_pipeline.mysql import _connect_mysql_from_env
from examples.quant_scenarios._daily_factor_pipeline.mysql import _seed_mysql_snapshots
from examples.quant_scenarios._daily_factor_pipeline.runtime import _resolve_artifacts_dir
from examples.quant_scenarios._daily_factor_pipeline.runtime import _trade_date
from examples.quant_scenarios._daily_factor_pipeline.runtime import _ts_for
from examples.quant_scenarios._daily_factor_pipeline.types import FactorRow
from examples.quant_scenarios._daily_factor_pipeline.types import Row
from examples.solutions.data_platform._shared._run_context_utils import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Types and Constants
# ============================================================================


@mutable
class _E2ERunState:
    """Private E2 E Run State."""

    trade_date: str
    base_dir: Path
    keep_artifacts: bool
    checkpoint_path: Path
    run_context: RunContext
    as_of_ts: str
    mysql_conn: object
    ddb_session: Optional[object]
    ddb_enabled: bool
    ddb_error: Optional[str]


@frozen
class _E2EPayloadParts:
    """Private E2 E Payload Parts."""

    spec: PipelineSpec
    result: object
    expanded_zipper: List[Row]
    factor_rows: List[FactorRow]
    factor_stats: Mapping[str, object]
    quality_snapshot: Mapping[str, object]
    quality_factor: Mapping[str, object]
    airflow_payload: Mapping[str, object]
    script_registry_info: Mapping[str, object]
    ddb_error: Optional[str]


# ============================================================================
# Helpers
# ============================================================================


def _ensure_pymysql_available() -> None:
    """Ensure pymysql available."""
    if not optional_available(optional('pymysql')):
        raise RuntimeError('pymysql is required to run the quant daily e2e demo')


def _prepare_e2e_state() -> _E2ERunState:
    """Prepare e2e state."""
    trade_date = _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    checkpoint_path = base_dir / 'snapshot_checkpoint.json'
    mysql_conn = _connect_mysql_from_env()
    run_context = build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_e2e',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    as_of_ts = as_of_ts_from_context(run_context)
    prev_rows, _ = _seed_mysql_snapshots(
        mysql_conn, TABLE_NAME, datetime(2026, 1, 2, tzinfo=timezone.utc)
    )
    store = FileCheckpointStore(str(checkpoint_path))
    store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})

    ddb_config = _ddb_env_config()
    ddb_session, ddb_enabled = _connect_dolphindb_from_env(
        enabled=ddb_config.get('enabled'),
    )
    if ddb_enabled and ddb_session is not None and ddb_config.get('reset'):
        _reset_dolphindb_tables(ddb_session)

    return _E2ERunState(
        trade_date=trade_date,
        base_dir=base_dir,
        keep_artifacts=keep_artifacts,
        checkpoint_path=checkpoint_path,
        run_context=run_context,
        as_of_ts=as_of_ts,
        mysql_conn=mysql_conn,
        ddb_session=ddb_session,
        ddb_enabled=ddb_enabled,
        ddb_error=None,
    )
