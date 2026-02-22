"""Quant daily E2E: A-share daily snapshot -> CDC/PIT -> factor -> CSV."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import random
import shutil
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_compat.attrs import mutable
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.cdc.checkpoint import build_checkpoint
from di_effect_data.cdc.checkpoint import build_watermark
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.events import parse_ts
from di_effect_data.cdc.zipper import apply_cdc_events
from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_data.runtime import RunContext
from di_effect_data.script_registry import ScriptArtifact
from di_effect_data.script_registry import ScriptRegistry
from di_effect_data.script_registry import compute_hash_path
from di_effect_dataeng.checks import resolve_quality_checks
from di_effect_dataeng.csv_utils import write_csv_rows
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io
from di_effect_dataeng.quality.core import run_quality_checks
from di_effect_db.dolphindb.client import create_dolphindb_session
from di_effect_db.dolphindb.client import run_dolphindb_script
from di_effect_db.mysql import create_mysql_connection
from di_effect_db.sql import read_sql_file
from di_effect_orchestration.airflow import AirflowAdapter
from di_effect_orchestration.xcom import cleanup_external_payloads
from di_effect_orchestration.xcom import externalize_payload
from di_effect_orchestration.xcom import materialize_payload
from di_effect_orchestration.xcom import safe_path_component
from examples.solutions.data_platform._shared._io_utils import write_json
from examples.solutions.data_platform._shared._run_context_utils import as_of_ts_from_context
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

FAKER = optional('faker')
PANDAS = optional('pandas')
DOLPHINDB = optional('dolphindb')

Row = Dict[str, object]
Event = Dict[str, object]
FactorRow = Dict[str, object]

TABLE_NAME = 'a_share_daily'
CHECKPOINT_KEY = 'a_share_daily_snapshot'
ZIPPER_STATE_KEY = 'a_share_daily_zipper_state'
BASE_DIR = Path(__file__).resolve().parents[1]
SQL_PATH = BASE_DIR / 'sql' / 'a_share_daily.sql'
DOS_PATH = BASE_DIR / 'scripts' / 'quant_factor_daily.dos'
REPO_ROOT = BASE_DIR.parents[1]
DEFAULT_E2E_ARTIFACTS_DIR = REPO_ROOT / 'var' / 'artifacts' / 'e2e'
ENV_FALLBACK_FILES = (
    REPO_ROOT / '.config' / 'env' / 'integration' / '.env.integration.local',
    REPO_ROOT / '.config' / 'env' / 'integration' / '.env.integration.example',
    REPO_ROOT / '.env.integration.local',
    REPO_ROOT / '.env.integration.example',
)
ENV_REQUIRED_MYSQL = (
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_MYSQL_DATABASE',
)

# ============================================================================
# Helpers
# ============================================================================


# Environment Helpers


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Read env."""
    value = os.getenv(name)
    if value:
        return value
    return default


def _load_env_file(path: Path) -> bool:
    """Load env file."""
    try:
        payload = path.read_text(encoding='utf-8')
    except FileNotFoundError:
        return False
    loaded = False
    for raw in payload.splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if not key or key in os.environ:
            continue
        if value and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        os.environ[key] = value
        loaded = True
    return loaded


def _ensure_integration_env(keys: Sequence[str]) -> None:
    """Ensure integration env."""
    if all(_env(key) for key in keys):
        return
    for candidate in ENV_FALLBACK_FILES:
        if candidate.is_file():
            _load_env_file(candidate)
            if all(_env(key) for key in keys):
                return
    missing = [key for key in keys if not _env(key)]
    if missing:
        raise RuntimeError(f'Missing required env: {", ".join(missing)}')


def _env_bool(name: str, default: bool = False) -> bool:
    """Read env bool."""
    raw = _env(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _resolve_artifacts_dir(trade_date: str) -> Tuple[Path, bool]:
    """Resolve artifacts dir."""
    base = _env('DI_EFFECT_E2E_ARTIFACTS_DIR')
    if not base:
        base = str(DEFAULT_E2E_ARTIFACTS_DIR)
    path = Path(base) / trade_date
    path.mkdir(parents=True, exist_ok=True)
    keep = _env_bool('DI_EFFECT_E2E_KEEP_ARTIFACTS', default=False)
    return path, keep


def _resolve_airflow_trade_date(default: Optional[str] = None) -> str:
    """Resolve airflow trade date."""
    override = _env('DI_EFFECT_E2E_TRADE_DATE')
    if override:
        return override.strip()[:10]
    for key in ('AIRFLOW_CTX_LOGICAL_DATE', 'AIRFLOW_CTX_EXECUTION_DATE', 'AIRFLOW_CTX_DS'):
        raw = _env(key)
        if raw:
            return raw.strip()[:10]
    if default:
        return default
    return _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))


def _resolve_airflow_run_id(context: Mapping[str, object]) -> str:
    """Resolve airflow run ID."""
    for key in ('AIRFLOW_CTX_DAG_RUN_ID',):
        raw = _env(key)
        if raw:
            return safe_path_component(raw)
    run_id = context.get('run_id')
    if run_id:
        return safe_path_component(str(run_id))
    dag_run = context.get('dag_run')
    if dag_run is not None:
        run_id = getattr(dag_run, 'run_id', None)
        if run_id:
            return safe_path_component(str(run_id))
    return 'unknown_run'


def _resolve_airflow_try_number(context: Mapping[str, object]) -> int:
    """Resolve airflow try number."""
    raw = _env('AIRFLOW_CTX_TRY_NUMBER')
    if raw:
        try:
            value = int(raw)
            if value > 0:
                return value
        except ValueError:
            pass
    ti = context.get('ti')
    if ti is not None:
        value = getattr(ti, 'try_number', None)
        if isinstance(value, int) and value > 0:
            return value
    return 1


# Time Helpers


def _trade_date(base: datetime, days: int = 0) -> str:
    """Return trade date."""
    return (base + timedelta(days=days)).strftime('%Y-%m-%d')


def _ts_for(trade_date: str, minutes: int) -> str:
    """Return timestamp for."""
    return f'{trade_date}T16:{minutes:02d}:00'


# Snapshot and CDC Helpers


def _build_symbols() -> List[str]:
    """Build symbols."""
    return [
        '600000.SH',
        '000001.SZ',
        '000300.SH',
        '600519.SH',
        '300750.SZ',
    ]


def _build_faker(seed: int = 42):
    """Build faker."""
    if not optional_available(FAKER):
        return None
    faker_module = FAKER.require('faker')
    fake = faker_module.Faker()
    fake.seed_instance(seed)
    return fake


def _build_snapshot(
    trade_date: str,
    symbols: Sequence[str],
    *,
    seed: int,
) -> List[Row]:
    """Build snapshot."""
    rng = random.Random(seed)
    fake = _build_faker(seed)
    rows: List[Row] = []
    for symbol in symbols:
        base_price = rng.uniform(8, 120)
        open_price = round(base_price, 3)
        close_price = round(base_price * (1 + rng.uniform(-0.03, 0.03)), 3)
        volume = rng.randint(500_000, 5_000_000)
        rows.append(
            {
                'trade_date': trade_date,
                'symbol': symbol,
                'open': open_price,
                'close': close_price,
                'volume': volume,
                'updated_at': _ts_for(trade_date, 0),
                'note': fake.company() if fake else 'seeded',
            }
        )
    return rows


def _apply_overwrites(
    rows: List[Row],
    *,
    seed: int,
) -> List[Row]:
    """Apply overwrites."""
    rng = random.Random(seed)
    updated = []
    for idx, row in enumerate(rows):
        new_row = dict(row)
        if idx % 2 == 0:
            delta = rng.uniform(-0.01, 0.01)
            new_row['close'] = round(float(new_row['close']) * (1 + delta), 3)
            new_row['volume'] = int(new_row['volume']) + rng.randint(10_000, 50_000)
            new_row['updated_at'] = _ts_for(str(new_row['trade_date']), 5)
        updated.append(new_row)
    updated.append(
        {
            'trade_date': rows[0]['trade_date'],
            'symbol': '688001.SH',
            'open': 55.2,
            'close': 56.1,
            'volume': 760_000,
            'updated_at': _ts_for(str(rows[0]['trade_date']), 7),
            'note': 'new',
        }
    )
    return updated


def _row_signature(row: Mapping[str, object]) -> Tuple[object, ...]:
    """Build row signature."""
    return (
        row.get('open'),
        row.get('close'),
        row.get('volume'),
    )


def _snapshot_map(rows: Iterable[Row]) -> Dict[str, Row]:
    """Build snapshot map."""
    mapped = {}
    for row in rows:
        key = f'{row.get("trade_date")}|{row.get("symbol")}'
        mapped[key] = row
    return mapped


def _build_cdc_events(
    prev_rows: Iterable[Row],
    current_rows: Iterable[Row],
    *,
    table: str,
) -> List[Event]:
    prev_map = _snapshot_map(prev_rows)
    curr_map = _snapshot_map(current_rows)
    events: List[Event] = []
    seq = 0

    for key in sorted(curr_map):
        current = curr_map[key]
        prev = prev_map.get(key)
        if prev is None:
            op = 'c'
        elif _row_signature(prev) != _row_signature(current):
            op = 'u'
        else:
            continue
        seq += 1
        source_ts = str(current.get('updated_at') or current.get('trade_date'))
        events.append(
            {
                'pk': key,
                'op': op,
                'source_ts': source_ts,
                'source_seq': seq,
                'ingest_ts': _shift_ts(source_ts, 1),
                'after': dict(current),
                'table': table,
            }
        )

    for key in sorted(prev_map):
        if key in curr_map:
            continue
        seq += 1
        prev = prev_map[key]
        source_ts = str(prev.get('updated_at') or prev.get('trade_date'))
        events.append(
            {
                'pk': key,
                'op': 'd',
                'source_ts': source_ts,
                'source_seq': seq,
                'ingest_ts': _shift_ts(source_ts, 1),
                'after': None,
                'table': table,
            }
        )

    return events


def _shift_ts(value: str, seconds: int) -> str:
    """Shift timestamp."""
    shifted = datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(
        tzinfo=timezone.utc
    ) + timedelta(seconds=seconds)
    return shifted.strftime('%Y-%m-%dT%H:%M:%S')


# MySQL Helpers


def _connect_mysql_from_env():
    """Connect MySQL from env."""
    _ensure_integration_env(ENV_REQUIRED_MYSQL)
    host = _env('DI_EFFECT_IT_MYSQL_HOST')
    if not host:
        raise RuntimeError('DI_EFFECT_IT_MYSQL_HOST is required')
    user = _env('DI_EFFECT_IT_MYSQL_USER')
    password = _env('DI_EFFECT_IT_MYSQL_PASSWORD')
    database = _env('DI_EFFECT_IT_MYSQL_DATABASE')
    port_raw = _env('DI_EFFECT_IT_MYSQL_PORT')
    port = int(port_raw) if port_raw else 3306
    try:
        return create_mysql_connection(
            host,
            user=user,
            password=password,
            database=database,
            port=port,
            autocommit=True,
        )
    except (ImportError, OSError, RuntimeError, TypeError, ValueError) as exc:
        target_user = user or '<unset>'
        target_db = database or '<unset>'
        target = f'{target_user}@{host}:{port}/{target_db}'
        raise RuntimeError(
            'MySQL connection failed. Ensure RUN-33 (tools/integration/docker-compose.integration.yml) '
            'is up and RUN-42 has created admin/legacy users, or update DI_EFFECT_IT_MYSQL_USER and '
            'DI_EFFECT_IT_MYSQL_PASSWORD (default stack uses admin).'
            f' target={target}'
        ) from exc


def _ensure_mysql_table(conn, table: str) -> None:
    """Ensure mysql table."""
    cursor = conn.cursor()
    cursor.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {table} (
            trade_date DATE NOT NULL,
            symbol VARCHAR(16) NOT NULL,
            open DOUBLE,
            close DOUBLE,
            volume BIGINT,
            updated_at DATETIME NOT NULL,
            note VARCHAR(64),
            PRIMARY KEY (trade_date, symbol)
        )
        """
    )
    cursor.close()


def _clear_mysql_table(conn, table: str) -> None:
    """Return clear MySQL table."""
    cursor = conn.cursor()
    cursor.execute(f'DELETE FROM {table}')
    cursor.close()


def _replace_mysql_rows(conn, table: str, rows: Iterable[Row]) -> None:
    """Replace MySQL rows."""
    cursor = conn.cursor()
    sql = (
        f'REPLACE INTO {table} '
        '(trade_date, symbol, open, close, volume, updated_at, note) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s)'
    )
    payload = [
        (
            row['trade_date'],
            row['symbol'],
            float(row['open']),
            float(row['close']),
            int(row['volume']),
            row['updated_at'].replace('T', ' '),
            row.get('note'),
        )
        for row in rows
    ]
    cursor.executemany(sql, payload)
    cursor.close()


def _read_mysql_rows(conn, table: str) -> List[Row]:
    """Read MySQL rows."""
    cursor = conn.cursor()
    cursor.execute(
        f'SELECT trade_date, symbol, open, close, volume, updated_at, note FROM {table} ORDER BY symbol'
    )
    columns = [col[0] for col in cursor.description]
    rows = [dict(zip(columns, item)) for item in cursor.fetchall()]
    cursor.close()
    return _normalize_mysql_snapshot_rows(rows)


def _seed_mysql_snapshots(conn, table: str, base_date: datetime) -> Tuple[List[Row], List[Row]]:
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


# Zipper Helpers


def _expand_zipper_rows(rows: Iterable[Row]) -> List[Row]:
    """Expand zipper rows."""
    expanded = []
    for row in rows:
        payload = row.get('payload')
        if isinstance(payload, str) and payload:
            data = json.loads(payload)
        elif isinstance(payload, Mapping):
            data = payload
        else:
            data = {}
        entry = dict(row)
        entry['trade_date'] = str(data.get('trade_date', ''))
        entry['symbol'] = str(data.get('symbol', ''))
        entry['open'] = float(data.get('open') or 0.0)
        entry['close'] = float(data.get('close') or 0.0)
        entry['volume'] = int(data.get('volume') or 0)
        expanded.append(entry)
    return expanded


def _load_zipper_state(path: Path) -> List[Row]:
    """Load zipper state."""
    store = FileCheckpointStore(str(path))
    payload = store.load(ZIPPER_STATE_KEY) or {}
    rows = payload.get('rows') or []
    return list(rows)


def _save_zipper_state(path: Path, rows: List[Row], updated_at: str) -> None:
    """Save zipper state."""
    store = FileCheckpointStore(str(path))
    store.save(ZIPPER_STATE_KEY, {'rows': rows, 'updated_at': updated_at})


def _select_as_of_rows(rows: Iterable[Row], *, as_of_ts: str) -> List[Row]:
    """Select as of rows."""
    as_of = parse_ts(as_of_ts)
    selected: List[Row] = []
    for row in rows:
        if row.get('op') == 'd':
            continue
        valid_from = row.get('valid_from_ts')
        valid_to = row.get('valid_to_ts')
        if not valid_from or not valid_to:
            continue
        if parse_ts(str(valid_from)) <= as_of < parse_ts(str(valid_to)):
            selected.append(row)
    return selected


# Factor and Quality Helpers


def _compute_factors(rows: Iterable[Row], *, trade_date: str, as_of_ts: str) -> Dict[str, object]:
    """Compute factors."""
    current = [
        row
        for row in _select_as_of_rows(rows, as_of_ts=as_of_ts)
        if row.get('trade_date') == trade_date
    ]
    if not current:
        return {'rows': [], 'stats': {'mu': 0.0, 'sigma': 0.0}, 'as_of_ts': as_of_ts}
    returns = [(row['symbol'], float(row['close']) / float(row['open']) - 1.0) for row in current]
    values = [item[1] for item in returns]
    mu = sum(values) / float(len(values))
    variance = sum((value - mu) ** 2 for value in values) / float(len(values))
    sigma = variance**0.5 or 1.0
    factor_rows = [
        {
            'trade_date': trade_date,
            'symbol': symbol,
            'ret': ret,
            'zscore': (ret - mu) / sigma,
        }
        for symbol, ret in returns
    ]
    return {
        'rows': factor_rows,
        'stats': {'mu': mu, 'sigma': sigma, 'count': len(factor_rows)},
        'as_of_ts': as_of_ts,
    }


def _factor_stats_from_rows(rows: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Return factor stats from rows."""
    values = [float(row.get('ret') or 0.0) for row in rows]
    if not values:
        return {'mu': 0.0, 'sigma': 0.0, 'count': 0}
    mu = sum(values) / float(len(values))
    variance = sum((value - mu) ** 2 for value in values) / float(len(values))
    sigma = variance**0.5 or 1.0
    return {'mu': mu, 'sigma': sigma, 'count': len(values)}


def _quality_snapshot_report(rows: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Build quality snapshot report."""
    checks = resolve_quality_checks(
        ('row_count', 'schema'),
        params={
            'row_count': {'min_rows': 1},
            'schema': {
                'expected': [
                    'trade_date',
                    'symbol',
                    'open',
                    'close',
                    'volume',
                    'updated_at',
                    'note',
                ],
                'allow_extra': False,
            },
        },
    )
    return run_quality_checks(list(rows), checks).to_dict()


def _quality_factor_report(rows: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Build quality factor report."""
    checks = resolve_quality_checks(
        ('row_count', 'schema'),
        params={
            'row_count': {'min_rows': 1},
            'schema': {
                'expected': ['trade_date', 'symbol', 'ret', 'zscore'],
                'allow_extra': False,
            },
        },
    )
    return run_quality_checks(list(rows), checks).to_dict()


# IO Helpers


def _write_csv(path: Path, rows: Iterable[Mapping[str, object]]) -> None:
    """Write csv."""
    write_csv_rows(path, rows, encoding='utf-8')


# MySQL Row Helpers


def _normalize_mysql_snapshot_rows(rows: Iterable[Mapping[str, object]]) -> List[Row]:
    """Normalize mysql snapshot rows."""
    normalized = []
    for row in rows:
        normalized.append(
            {
                'trade_date': str(row['trade_date']),
                'symbol': str(row['symbol']),
                'open': float(row['open']),
                'close': float(row['close']),
                'volume': int(row['volume']),
                'updated_at': str(row['updated_at']).replace(' ', 'T'),
                'note': row.get('note'),
            }
        )
    return normalized


def _maybe_normalize_mysql_rows(rows: List[Row]) -> List[Row]:
    """Return maybe normalize MySQL rows."""
    if not rows:
        return rows
    required = ('trade_date', 'symbol', 'open', 'close', 'volume', 'updated_at')
    if all(key in rows[0] for key in required):
        return _normalize_mysql_snapshot_rows(rows)
    return rows


# MySQL IO Helpers


class _MySQLExecutor:
    def __init__(self, conn) -> None:
        self._conn = conn

    def _normalize_params(self, params: Mapping[str, object]) -> Optional[Mapping[str, object]]:
        """Normalize params."""
        return dict(params) if params else None

    def fetch_sql(self, sql: str, params: Mapping[str, object]) -> List[Row]:
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, self._normalize_params(params))
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return _maybe_normalize_mysql_rows(rows)
        finally:
            cursor.close()

    def execute_sql(self, sql: str, params: Mapping[str, object]) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, self._normalize_params(params))
            committer = getattr(self._conn, 'commit', None)
            if callable(committer):
                committer()
            return cursor.rowcount
        finally:
            cursor.close()

    def fetch_path(self, path: str, params: Mapping[str, object]) -> List[Row]:
        return self.fetch_sql(read_sql_file(path), params)

    def execute_path(self, path: str, params: Mapping[str, object]) -> int:
        return self.execute_sql(read_sql_file(path), params)


# DolphinDB Helpers


def _ddb_schema_spec(schema: str) -> Dict[str, object]:
    """Build DDB schema spec."""
    key = str(schema or 'zipper').lower()
    if key == 'factor':
        return {
            'columns': ['trade_date', 'symbol', 'ret', 'zscore'],
            'types': ['STRING', 'STRING', 'DOUBLE', 'DOUBLE'],
            'partition_col': 'symbol',
            'data_var': 'factor_df',
        }
    return {
        'columns': [
            'trade_date',
            'symbol',
            'open',
            'close',
            'volume',
            'pk',
            'payload',
            'valid_from_ts',
            'valid_to_ts',
            'is_current',
            'version',
            'op',
            'source_ts',
            'source_seq',
            'ingest_ts',
            'hash',
        ],
        'types': [
            'STRING',
            'STRING',
            'DOUBLE',
            'DOUBLE',
            'LONG',
            'STRING',
            'STRING',
            'STRING',
            'STRING',
            'BOOL',
            'INT',
            'SYMBOL',
            'STRING',
            'LONG',
            'STRING',
            'STRING',
        ],
        'partition_col': 'symbol',
        'data_var': 'zipper_df',
    }


def _ensure_ddb_table(session, database: str, table_name: str, schema: str) -> Dict[str, object]:
    """Ensure ddb table."""
    spec = _ddb_schema_spec(schema)
    columns = '`' + '`'.join(spec['columns'])
    types = '[' + ', '.join(spec['types']) + ']'
    schema_expr = f'table(1:0, {columns}, {types})'
    session.run(
        f'if (!existsDatabase("{database}")) {{ database("{database}", HASH, [STRING, 16]) }}'
    )
    session.run(
        f'''
schema = {schema_expr}
if (!existsTable("{database}", "{table_name}")) {{
    db = database("{database}")
    db.createPartitionedTable(schema, `{table_name}, `{spec['partition_col']})
}}
'''
    )
    return spec


def _reset_ddb_table(session, database: str, table_name: str) -> None:
    """Reset DDB table."""
    session.run(
        f'''
if (existsDatabase("{database}")) {{
    db = database("{database}")
    if (existsTable("{database}", "{table_name}")) {{
        dropTable(db, "{table_name}")
    }}
}}
'''
    )


def _reset_dolphindb_tables(session) -> None:
    """Reset dolphindb tables."""
    _reset_ddb_table(session, 'dfs://ods', 'a_share_daily_zipper')
    _reset_ddb_table(session, 'dfs://factor', 'a_share_factor_daily')


def _write_dolphindb(
    meta: Mapping[str, object],
    rows: List[Row],
    *,
    session,
    table_name: str,
    database: str,
) -> int:
    """Write dolphindb."""
    mode = str(meta.get('sink.mode') or '').lower()
    schema_key = str(meta.get('sink.schema') or 'zipper').lower()
    if not rows:
        return 0
    if not optional_available(PANDAS):
        raise RuntimeError('pandas is required for DolphinDB upload')
    pandas_module = PANDAS.require('pandas')
    spec = _ddb_schema_spec(schema_key)
    df = pandas_module.DataFrame(rows, columns=spec['columns'])
    uploader = getattr(session, 'upload', None)
    if not callable(uploader):
        raise TypeError('dolphindb session upload not available')
    if mode == 'defer':
        return len(rows)
    uploader({spec['data_var']: df})
    _ensure_ddb_table(session, database, table_name, schema_key)
    session.run(f'tableInsert(loadTable("{database}", "{table_name}"), {spec["data_var"]})')
    return len(rows)


def _run_dolphindb_factor_script(
    session,
    *,
    script_path: Path,
    trade_date: str,
    as_of_ts: str,
    source_table: str,
    target_table: str,
) -> Optional[List[FactorRow]]:
    """Run dolphindb factor script."""
    _ensure_ddb_table(session, 'dfs://factor', target_table, 'factor')
    run_dolphindb_script(session, str(script_path), params={})
    result = session.run(
        f'calc_daily_factor_asof("{trade_date}", "{source_table}", "{target_table}", "{as_of_ts}")'
    )
    if result is None:
        return None
    if isinstance(result, list):
        return result
    to_dict = getattr(result, 'to_dict', None)
    if callable(to_dict):
        payload = result.to_dict(orient='records')
        return list(payload)
    return None


# IO Manager


def _build_io_manager(
    *,
    mysql_conn,
    ddb_session,
    base_dir: Path,
    ddb_enabled: bool,
) -> IOManager:
    """Build io manager."""
    manager = IOManager()

    def _write_dolphin(meta: Mapping[str, object], rows: List[Row]) -> int:
        mode = str(meta.get('sink.mode') or '').lower()
        if not ddb_enabled or ddb_session is None or mode == 'defer':
            path = base_dir / f'{meta.get("sink.table", "ddb")}.json'
            write_json(path, rows)
            return len(rows)
        return _write_dolphindb(
            meta,
            rows,
            session=ddb_session,
            table_name=str(meta.get('sink.table')),
            database=str(meta.get('sink.database')),
        )

    executor = _MySQLExecutor(mysql_conn) if mysql_conn is not None else None
    register_rdbms_io(manager, executor=executor)
    register_file_io(manager)
    register_dolphindb_io(manager, writer=_write_dolphin)
    return manager


def _build_quant_daily_source() -> Mapping[str, object]:
    """Build source spec."""
    source_mysql = rdbms_source(table=TABLE_NAME)
    source_mysql['pk'] = {TABLE_NAME: ['trade_date', 'symbol']}
    return source_mysql


def _build_quant_daily_sinks(checkpoint_path: Path) -> Dict[str, object]:
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path=str(checkpoint_path.parent / 'a_share_daily_zipper.json'),
    )
    sink_zipper['sink.schema'] = 'zipper'
    sink_factor_ddb = dolphindb_sink(
        database='dfs://factor',
        table='a_share_factor_daily',
        path=str(checkpoint_path.parent / 'a_share_factor_daily.json'),
        mode='defer',
    )
    sink_factor_ddb['sink.schema'] = 'factor'
    sink_factor_csv = file_sink(
        path=str(checkpoint_path.parent / 'a_share_factor_daily.csv'),
        fmt='csv',
    )
    sink_checkpoint = file_sink(
        path=str(checkpoint_path.parent / 'cdc_checkpoint.json'),
        fmt='json',
    )
    sink_watermark = file_sink(
        path=str(checkpoint_path.parent / 'cdc_watermark.json'),
        fmt='json',
    )
    sink_factor_stats = file_sink(
        path=str(checkpoint_path.parent / 'factor_stats.json'),
        fmt='json',
    )
    sink_quality_snapshot = file_sink(
        path=str(checkpoint_path.parent / 'quality_snapshot.json'),
        fmt='json',
    )
    sink_quality_factor = file_sink(
        path=str(checkpoint_path.parent / 'quality_factor.json'),
        fmt='json',
    )
    return {
        'zipper': sink_zipper,
        'factor_ddb': sink_factor_ddb,
        'factor_csv': sink_factor_csv,
        'checkpoint': sink_checkpoint,
        'watermark': sink_watermark,
        'factor_stats': sink_factor_stats,
        'quality_snapshot': sink_quality_snapshot,
        'quality_factor': sink_quality_factor,
    }


def _build_quant_daily_extract_step(source_mysql: Mapping[str, object], checkpoint_path: Path):
    return extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            'sql.path': str(SQL_PATH),
            'sql.dialect': 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(checkpoint_path),
        },
    )


def _make_quality_snapshot_step():
    @step(name='quality_snapshot', inputs=('daily_snapshot',), outputs=('quality_snapshot',))
    def quality_snapshot(rows: List[Row]) -> Dict[str, object]:
        return _quality_snapshot_report(rows)

    return quality_snapshot


def _make_build_cdc_step(*, checkpoint_path: Path, trade_date: str):
    @step(name='build_cdc', inputs=('daily_snapshot',), outputs=('cdc_payload',))
    def build_cdc(snapshot: List[Row]) -> Dict[str, object]:
        store = FileCheckpointStore(str(checkpoint_path))
        prev_payload = store.load(CHECKPOINT_KEY) or {}
        prev_rows = prev_payload.get('rows') or []
        events = _build_cdc_events(prev_rows, snapshot, table=TABLE_NAME)
        normalized = normalize_cdc_events(events)
        store.save(CHECKPOINT_KEY, {'rows': snapshot, 'updated_at': _ts_for(trade_date, 8)})
        zipper_state_path = checkpoint_path.parent / 'zipper_state.json'
        zipper_rows = _load_zipper_state(zipper_state_path)
        if not zipper_rows and prev_rows:
            baseline_events = _build_cdc_events([], prev_rows, table=TABLE_NAME)
            zipper_rows = apply_cdc_events(zipper_rows, baseline_events)
        zipper_rows = apply_cdc_events(zipper_rows, normalized)
        _save_zipper_state(zipper_state_path, zipper_rows, updated_at=_ts_for(trade_date, 9))
        return {
            'events': normalized,
            'checkpoint': build_checkpoint(normalized, table=TABLE_NAME),
            'watermark': build_watermark(normalized, job='a_share_daily', table_name=TABLE_NAME),
            'zipper_rows': zipper_rows,
        }

    return build_cdc


def _make_select_events_step():
    @step(name='select_events', inputs=('cdc_payload',), outputs=('cdc_events',))
    def select_events(payload: Mapping[str, object]) -> List[Event]:
        return list(payload.get('events') or [])

    return select_events


def _make_select_checkpoint_step():
    @step(name='select_checkpoint', inputs=('cdc_payload',), outputs=('cdc_checkpoint',))
    def select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
        return dict(payload.get('checkpoint') or {})

    return select_checkpoint


def _make_select_watermark_step():
    @step(name='select_watermark', inputs=('cdc_payload',), outputs=('cdc_watermark',))
    def select_watermark(payload: Mapping[str, object]) -> Dict[str, object]:
        return dict(payload.get('watermark') or {})

    return select_watermark


def _make_merge_zipper_step():
    @step(name='merge_zipper', inputs=('cdc_payload',), outputs=('zipper_rows',))
    def merge_zipper(payload: Mapping[str, object]) -> List[Row]:
        return list(payload.get('zipper_rows') or [])

    return merge_zipper


def _make_expand_zipper_step():
    @step(name='expand_zipper', inputs=('zipper_rows',), outputs=('zipper_expanded',))
    def expand_zipper(rows: List[Row]) -> List[Row]:
        return _expand_zipper_rows(rows)

    return expand_zipper


def _make_compute_factor_step(*, run_context: RunContext, trade_date: str):
    @step(name='compute_factor', inputs=('zipper_expanded',), outputs=('factor_payload',))
    def compute_factor(rows: List[Row]) -> Dict[str, object]:
        as_of_ts = as_of_ts_from_context(run_context)
        return _compute_factors(rows, trade_date=trade_date, as_of_ts=as_of_ts)

    return compute_factor


def _make_select_factor_rows_step():
    @step(name='select_factor_rows', inputs=('factor_payload',), outputs=('factor_rows',))
    def select_factor_rows(payload: Mapping[str, object]) -> List[FactorRow]:
        return list(payload.get('rows') or [])

    return select_factor_rows


def _make_quality_factor_step():
    @step(name='quality_factor', inputs=('factor_rows',), outputs=('quality_factor',))
    def quality_factor(rows: List[FactorRow]) -> Dict[str, object]:
        return _quality_factor_report(rows)

    return quality_factor


def _make_select_factor_stats_step():
    @step(name='select_factor_stats', inputs=('factor_payload',), outputs=('factor_stats',))
    def select_factor_stats(payload: Mapping[str, object]) -> Dict[str, object]:
        return dict(payload.get('stats') or {})

    return select_factor_stats


def _build_quant_daily_load_steps(sinks: Mapping[str, object]) -> Dict[str, object]:
    return {
        'zipper': load_step(
            name='load_zipper_ddb', inputs=('zipper_expanded',), sink=sinks['zipper']
        ),
        'factor_ddb': load_step(
            name='load_factor_ddb', inputs=('factor_rows',), sink=sinks['factor_ddb']
        ),
        'factor_csv': load_step(
            name='load_factor_csv', inputs=('factor_rows',), sink=sinks['factor_csv']
        ),
        'checkpoint': load_step(
            name='load_checkpoint', inputs=('cdc_checkpoint',), sink=sinks['checkpoint']
        ),
        'watermark': load_step(
            name='load_watermark', inputs=('cdc_watermark',), sink=sinks['watermark']
        ),
        'factor_stats': load_step(
            name='load_factor_stats', inputs=('factor_stats',), sink=sinks['factor_stats']
        ),
        'quality_snapshot': load_step(
            name='load_quality_snapshot',
            inputs=('quality_snapshot',),
            sink=sinks['quality_snapshot'],
        ),
        'quality_factor': load_step(
            name='load_quality_factor',
            inputs=('quality_factor',),
            sink=sinks['quality_factor'],
        ),
    }


# Pipeline Builders


def _build_quant_daily_pipeline(
    *,
    checkpoint_path: Path,
    trade_date: str,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    run_context = run_context or build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_e2e',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    source_mysql = _build_quant_daily_source()
    sinks = _build_quant_daily_sinks(checkpoint_path)
    extract = _build_quant_daily_extract_step(source_mysql, checkpoint_path)
    quality_snapshot = _make_quality_snapshot_step()
    build_cdc = _make_build_cdc_step(checkpoint_path=checkpoint_path, trade_date=trade_date)
    select_events = _make_select_events_step()
    select_checkpoint = _make_select_checkpoint_step()
    select_watermark = _make_select_watermark_step()
    merge_zipper = _make_merge_zipper_step()
    expand_zipper = _make_expand_zipper_step()
    compute_factor = _make_compute_factor_step(run_context=run_context, trade_date=trade_date)
    select_factor_rows = _make_select_factor_rows_step()
    quality_factor = _make_quality_factor_step()
    select_factor_stats = _make_select_factor_stats_step()
    load_steps = _build_quant_daily_load_steps(sinks)

    return (
        pipeline(
            'a_share_daily_e2e',
            metadata={
                'partition.granularity': 'day',
                'backfill.window': f'{trade_date}/{trade_date}',
                'catalog.owner': 'quant-research',
                'ownership.team': 'quant-platform',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner('quant-platform')
        .tags('batch', 'cdc', 'pit', 'quant')
        .steps(
            extract,
            quality_snapshot,
            build_cdc,
            select_events,
            select_checkpoint,
            select_watermark,
            merge_zipper,
            expand_zipper,
            compute_factor,
            select_factor_rows,
            quality_factor,
            select_factor_stats,
            load_steps['zipper'],
            load_steps['factor_ddb'],
            load_steps['factor_csv'],
            load_steps['checkpoint'],
            load_steps['watermark'],
            load_steps['factor_stats'],
            load_steps['quality_snapshot'],
            load_steps['quality_factor'],
        )
        .build()
    )


def _build_quant_daily_cdc_pipeline(
    *,
    checkpoint_path: Path,
    trade_date: str,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    run_context = run_context or build_run_context(
        trade_date=trade_date,
        run_id=f'run_{trade_date}_cdc',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )
    source_mysql = rdbms_source(table=TABLE_NAME)
    source_mysql['pk'] = {TABLE_NAME: ['trade_date', 'symbol']}
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path=str(checkpoint_path.parent / 'a_share_daily_zipper.json'),
    )
    sink_zipper['sink.schema'] = 'zipper'
    sink_checkpoint = file_sink(
        path=str(checkpoint_path.parent / 'cdc_checkpoint.json'),
        fmt='json',
    )
    sink_watermark = file_sink(
        path=str(checkpoint_path.parent / 'cdc_watermark.json'),
        fmt='json',
    )

    extract = extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            'sql.path': str(SQL_PATH),
            'sql.dialect': 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(checkpoint_path),
        },
    )

    build_cdc = _make_build_cdc_step(checkpoint_path=checkpoint_path, trade_date=trade_date)
    select_events = _make_select_events_step()
    select_checkpoint = _make_select_checkpoint_step()
    select_watermark = _make_select_watermark_step()
    merge_zipper = _make_merge_zipper_step()
    expand_zipper = _make_expand_zipper_step()

    load_zipper = load_step(
        name='load_zipper_ddb',
        inputs=('zipper_expanded',),
        sink=sink_zipper,
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sink_checkpoint,
    )
    load_watermark = load_step(
        name='load_watermark',
        inputs=('cdc_watermark',),
        sink=sink_watermark,
    )

    return (
        pipeline(
            'a_share_daily_cdc_pit',
            metadata={
                'partition.granularity': 'day',
                'backfill.window': f'{trade_date}/{trade_date}',
                'catalog.owner': 'quant-research',
                'ownership.team': 'quant-platform',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner('quant-platform')
        .tags('batch', 'cdc', 'pit')
        .steps(
            extract,
            build_cdc,
            select_events,
            select_checkpoint,
            select_watermark,
            merge_zipper,
            expand_zipper,
            load_zipper,
            load_checkpoint,
            load_watermark,
        )
        .build()
    )


def _register_scripts(base_dir: Path) -> Dict[str, object]:
    """Register scripts."""
    registry = ScriptRegistry()
    sql_artifact = ScriptArtifact(
        script_id='a_share_daily_snapshot_sql',
        path=str(SQL_PATH),
        hash=compute_hash_path(str(SQL_PATH)),
        owner='quant-research',
        reads=(TABLE_NAME,),
        writes=('daily_snapshot',),
        tags=('researcher', 'sql'),
    )
    dos_artifact = ScriptArtifact(
        script_id='quant_factor_daily',
        path=str(DOS_PATH),
        hash=compute_hash_path(str(DOS_PATH)),
        owner='quant-research',
        reads=('a_share_daily_zipper',),
        writes=('a_share_factor_daily',),
        tags=('researcher', 'dos'),
    )
    registry.register(sql_artifact)
    registry.register(dos_artifact)
    registry_path = base_dir / 'script_registry.json'
    registry.save_json(str(registry_path))
    return {
        'registry_path': str(registry_path),
        'scripts': [sql_artifact.to_dict(), dos_artifact.to_dict()],
    }


# Orchestration Helpers


def _export_airflow_payload(spec: PipelineSpec) -> Dict[str, object]:
    """Build export airflow payload."""
    adapter = AirflowAdapter()
    return dict(adapter.export(spec))


def _step_output_key(step: StepSpec) -> str:
    """Build step output key."""
    outputs = getattr(step, 'outputs', None)
    if outputs:
        return outputs[0]
    return getattr(step, 'name', 'step')


def _build_dataset_producers(spec: PipelineSpec) -> Dict[str, str]:
    """Build dataset producers."""
    producers: Dict[str, str] = {}
    for step_spec in spec.ordered_steps():
        producers[_step_output_key(step_spec)] = step_spec.name
    return producers


def _resolve_sink_meta(meta: Mapping[str, object], *, base_dir: Path) -> Dict[str, object]:
    """Resolve sink meta."""
    resolved = dict(meta)
    if 'sink.path' in resolved:
        original = Path(str(resolved['sink.path']))
        resolved['sink.path'] = str(base_dir / original.name)
    return resolved


@frozen
class _AirflowStepContext:
    trade_date: str
    base_dir: Path
    run_id: str
    attempt: int


def _build_airflow_step_context(context: Mapping[str, object]) -> _AirflowStepContext:
    trade_date = _resolve_airflow_trade_date()
    base_dir, _ = _resolve_artifacts_dir(trade_date)
    return _AirflowStepContext(
        trade_date=trade_date,
        base_dir=base_dir,
        run_id=_resolve_airflow_run_id(context),
        attempt=_resolve_airflow_try_number(context),
    )


def _run_airflow_cleanup(step_ctx: _AirflowStepContext) -> Dict[str, object]:
    removed = cleanup_external_payloads(base_dir=step_ctx.base_dir, run_id=step_ctx.run_id)
    return {'removed': removed}


def _run_airflow_io_step(
    *,
    step: StepSpec,
    meta: Mapping[str, object],
    dataset_producers: Mapping[str, str],
    context: Mapping[str, object],
    step_ctx: _AirflowStepContext,
) -> object:
    resolved_meta = _resolve_sink_meta(meta, base_dir=step_ctx.base_dir)
    mysql_conn = None
    ddb_session = None
    ddb_enabled = _env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
    try:
        if 'source.type' in resolved_meta:
            mysql_conn = _connect_mysql_from_env()
        if ddb_enabled and optional_available(DOLPHINDB):
            ddb_session = create_dolphindb_session(
                _env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
        io_manager = _build_io_manager(
            mysql_conn=mysql_conn,
            ddb_session=ddb_session,
            base_dir=step_ctx.base_dir,
            ddb_enabled=ddb_enabled,
        )
        if 'source.type' in resolved_meta:
            output = io_manager.read(resolved_meta)
            return externalize_payload(
                output,
                base_dir=step_ctx.base_dir,
                key=step.name,
                run_id=step_ctx.run_id,
                attempt=step_ctx.attempt,
            )
        inputs = _pull_inputs_from_xcom(
            step=step, dataset_producers=dataset_producers, context=context
        )
        if not inputs:
            raise ValueError('sink step requires inputs')
        return io_manager.write(resolved_meta, inputs[0])
    finally:
        if mysql_conn is not None:
            closer = getattr(mysql_conn, 'close', None)
            if callable(closer):
                closer()
        if ddb_session is not None:
            closer = getattr(ddb_session, 'close', None)
            if callable(closer):
                closer()


def _run_airflow_python_step(
    *,
    step: StepSpec,
    dataset_producers: Mapping[str, str],
    context: Mapping[str, object],
    step_ctx: _AirflowStepContext,
) -> object:
    inputs = _pull_inputs_from_xcom(step=step, dataset_producers=dataset_producers, context=context)
    output = step.fn(*inputs)
    return externalize_payload(
        output,
        base_dir=step_ctx.base_dir,
        key=step.name,
        run_id=step_ctx.run_id,
        attempt=step_ctx.attempt,
    )


def _pull_inputs_from_xcom(
    *,
    step: StepSpec,
    dataset_producers: Mapping[str, str],
    context: Mapping[str, object],
) -> List[object]:
    """Pull inputs from xcom."""
    inputs: List[object] = []
    ti = context.get('ti')
    if ti is None:
        raise RuntimeError('Airflow task instance not found in context')
    for name in getattr(step, 'inputs', ()) or ():
        producer = dataset_producers.get(name)
        if producer is None:
            raise KeyError(f'No producer found for dataset {name!r}')
        inputs.append(materialize_payload(ti.xcom_pull(task_ids=producer)))
    return inputs


def _run_quant_daily_airflow_step(*, step_name: str, **context) -> object:
    spec = _build_quant_daily_airflow_pipeline()
    dataset_producers = _build_dataset_producers(spec)
    step = spec.step(step_name)
    meta = step.metadata or {}
    step_ctx = _build_airflow_step_context(context)

    if step.name == 'cleanup_xcom':
        return _run_airflow_cleanup(step_ctx)
    if 'source.type' in meta or 'sink.type' in meta:
        return _run_airflow_io_step(
            step=step,
            meta=meta,
            dataset_producers=dataset_producers,
            context=context,
            step_ctx=step_ctx,
        )
    return _run_airflow_python_step(
        step=step,
        dataset_producers=dataset_producers,
        context=context,
        step_ctx=step_ctx,
    )


def _build_airflow_sinks() -> Dict[str, object]:
    sink_zipper = dolphindb_sink(
        database='dfs://ods',
        table='a_share_daily_zipper',
        path='a_share_daily_zipper.json',
    )
    sink_zipper['sink.schema'] = 'zipper'
    return {
        'zipper': sink_zipper,
        'factor_csv': file_sink(path='a_share_factor_daily.csv', fmt='csv'),
        'checkpoint': file_sink(path='cdc_checkpoint.json', fmt='json'),
        'watermark': file_sink(path='cdc_watermark.json', fmt='json'),
        'factor_stats': file_sink(path='factor_stats.json', fmt='json'),
        'quality_snapshot': file_sink(path='quality_snapshot.json', fmt='json'),
        'quality_factor': file_sink(path='quality_factor.json', fmt='json'),
    }


def _build_airflow_extract_step(source_mysql: Mapping[str, object]):
    return extract_step(
        name='extract_mysql_snapshot',
        source=source_mysql,
        outputs=('daily_snapshot',),
        metadata={
            'sql.path': str(SQL_PATH),
            'sql.dialect': 'mysql',
            'checkpoint.key': CHECKPOINT_KEY,
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': 'snapshot_checkpoint.json',
        },
    )


def _make_airflow_seed_step(trade_date_default: str):
    @step(name='seed_mysql_snapshot', outputs=('seed_info',))
    def seed_mysql_snapshot() -> Dict[str, object]:
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        base_dir, _ = _resolve_artifacts_dir(trade_date)
        checkpoint_path = base_dir / 'snapshot_checkpoint.json'
        mysql_conn = _connect_mysql_from_env()
        prev_rows: List[Row] = []
        try:
            seed_date = datetime.strptime(trade_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            prev_rows, _ = _seed_mysql_snapshots(mysql_conn, TABLE_NAME, seed_date)
            store = FileCheckpointStore(str(checkpoint_path))
            store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})
        finally:
            closer = getattr(mysql_conn, 'close', None)
            if callable(closer):
                closer()

        ddb_enabled = _env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
        reset_ddb = _env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True)
        if ddb_enabled and optional_available(DOLPHINDB) and reset_ddb:
            ddb_session = create_dolphindb_session(
                _env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
            try:
                _reset_dolphindb_tables(ddb_session)
            finally:
                closer = getattr(ddb_session, 'close', None)
                if callable(closer):
                    closer()

        return {'trade_date': trade_date, 'seed_rows': len(prev_rows)}

    return seed_mysql_snapshot


def _make_airflow_build_cdc_step(trade_date_default: str):
    @step(name='build_cdc', inputs=('daily_snapshot',), outputs=('cdc_payload',))
    def build_cdc(snapshot: List[Row]) -> Dict[str, object]:
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        base_dir, _ = _resolve_artifacts_dir(trade_date)
        checkpoint_path = base_dir / 'snapshot_checkpoint.json'
        store = FileCheckpointStore(str(checkpoint_path))
        prev_payload = store.load(CHECKPOINT_KEY) or {}
        prev_rows = prev_payload.get('rows') or []
        events = _build_cdc_events(prev_rows, snapshot, table=TABLE_NAME)
        normalized = normalize_cdc_events(events)
        store.save(CHECKPOINT_KEY, {'rows': snapshot, 'updated_at': _ts_for(trade_date, 8)})
        zipper_state_path = checkpoint_path.parent / 'zipper_state.json'
        zipper_rows = _load_zipper_state(zipper_state_path)
        if not zipper_rows and prev_rows:
            baseline_events = _build_cdc_events([], prev_rows, table=TABLE_NAME)
            zipper_rows = apply_cdc_events(zipper_rows, baseline_events)
        zipper_rows = apply_cdc_events(zipper_rows, normalized)
        _save_zipper_state(zipper_state_path, zipper_rows, updated_at=_ts_for(trade_date, 9))
        return {
            'events': normalized,
            'checkpoint': build_checkpoint(normalized, table=TABLE_NAME),
            'watermark': build_watermark(normalized, job='a_share_daily', table_name=TABLE_NAME),
            'zipper_rows': zipper_rows,
        }

    return build_cdc


def _make_airflow_compute_factor_step(trade_date_default: str):
    @step(name='compute_factor', inputs=('zipper_expanded',), outputs=('factor_payload',))
    def compute_factor(rows: List[Row]) -> Dict[str, object]:
        trade_date = _resolve_airflow_trade_date(trade_date_default)
        step_context = build_run_context(
            trade_date=trade_date,
            run_id=f'run_{trade_date}_airflow_detail',
            frequency='1d',
            universe_id='CSI300',
            calendar_id='SSE',
            symbology_id='INTERNAL_V1',
        )
        as_of_ts = as_of_ts_from_context(step_context)
        factor_rows: List[FactorRow] = []
        ddb_error = None
        ddb_enabled = _env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
        if ddb_enabled and optional_available(DOLPHINDB):
            ddb_session = create_dolphindb_session(
                _env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
            try:
                ddb_result = _run_dolphindb_factor_script(
                    ddb_session,
                    script_path=DOS_PATH,
                    trade_date=trade_date,
                    as_of_ts=as_of_ts,
                    source_table='a_share_daily_zipper',
                    target_table='a_share_factor_daily',
                )
                if ddb_result:
                    factor_rows = ddb_result
            except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
                ddb_error = str(exc)
            finally:
                closer = getattr(ddb_session, 'close', None)
                if callable(closer):
                    closer()

        if factor_rows:
            return {
                'rows': factor_rows,
                'stats': _factor_stats_from_rows(factor_rows),
                'dolphindb_error': ddb_error,
                'as_of_ts': as_of_ts,
            }
        return _compute_factors(rows, trade_date=trade_date, as_of_ts=as_of_ts)

    return compute_factor


def _make_airflow_cleanup_step():
    @step(name='cleanup_xcom')
    def cleanup_xcom() -> Dict[str, object]:
        return {'removed': 0}

    return cleanup_xcom


def _build_quant_daily_airflow_pipeline(
    *,
    run_context: Optional[RunContext] = None,
) -> PipelineSpec:
    trade_date_default = _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    run_context = run_context or build_run_context(
        trade_date=trade_date_default,
        run_id=f'run_{trade_date_default}_airflow_detail',
        frequency='1d',
        universe_id='CSI300',
        calendar_id='SSE',
        symbology_id='INTERNAL_V1',
    )

    seed_mysql_snapshot = _make_airflow_seed_step(trade_date_default)
    source_mysql = _build_quant_daily_source()
    sinks = _build_airflow_sinks()
    extract = _build_airflow_extract_step(source_mysql)
    quality_snapshot = _make_quality_snapshot_step()
    build_cdc = _make_airflow_build_cdc_step(trade_date_default)
    select_events = _make_select_events_step()
    select_checkpoint = _make_select_checkpoint_step()
    select_watermark = _make_select_watermark_step()
    merge_zipper = _make_merge_zipper_step()
    expand_zipper = _make_expand_zipper_step()
    compute_factor = _make_airflow_compute_factor_step(trade_date_default)
    select_factor_rows = _make_select_factor_rows_step()
    quality_factor = _make_quality_factor_step()
    select_factor_stats = _make_select_factor_stats_step()
    cleanup_xcom = _make_airflow_cleanup_step()

    load_zipper = load_step(
        name='load_zipper_ddb',
        inputs=('zipper_expanded',),
        sink=sinks['zipper'],
    )
    load_factor_csv = load_step(
        name='load_factor_csv',
        inputs=('factor_rows',),
        sink=sinks['factor_csv'],
    )
    load_checkpoint = load_step(
        name='load_checkpoint',
        inputs=('cdc_checkpoint',),
        sink=sinks['checkpoint'],
    )
    load_watermark = load_step(
        name='load_watermark',
        inputs=('cdc_watermark',),
        sink=sinks['watermark'],
    )
    load_factor_stats = load_step(
        name='load_factor_stats',
        inputs=('factor_stats',),
        sink=sinks['factor_stats'],
    )
    load_quality_snapshot = load_step(
        name='load_quality_snapshot',
        inputs=('quality_snapshot',),
        sink=sinks['quality_snapshot'],
    )
    load_quality_factor = load_step(
        name='load_quality_factor',
        inputs=('quality_factor',),
        sink=sinks['quality_factor'],
    )

    return (
        pipeline(
            'a_share_daily_factor',
            metadata={
                'partition.granularity': 'day',
                'catalog.owner': 'quant-research',
                'ownership.team': 'quant-platform',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .schedule('@daily')
        .owner('quant-platform')
        .tags('batch', 'cdc', 'pit', 'quant')
        .steps(
            seed_mysql_snapshot,
            extract,
            quality_snapshot,
            build_cdc,
            select_events,
            select_checkpoint,
            select_watermark,
            merge_zipper,
            expand_zipper,
            load_zipper,
            compute_factor,
            select_factor_rows,
            quality_factor,
            select_factor_stats,
            load_factor_csv,
            load_checkpoint,
            load_watermark,
            load_factor_stats,
            load_quality_snapshot,
            load_quality_factor,
            cleanup_xcom,
        )
        .edges(
            ('seed_mysql_snapshot', 'extract_mysql_snapshot'),
            ('load_zipper_ddb', 'compute_factor'),
            ('load_factor_csv', 'cleanup_xcom'),
            ('load_factor_stats', 'cleanup_xcom'),
            ('load_quality_snapshot', 'cleanup_xcom'),
            ('load_quality_factor', 'cleanup_xcom'),
            ('load_checkpoint', 'cleanup_xcom'),
            ('load_watermark', 'cleanup_xcom'),
            ('load_zipper_ddb', 'cleanup_xcom'),
        )
        .build()
    )


# E2E Runners


def _run_quant_daily_cdc_pit(*, trade_date: Optional[str] = None) -> Dict[str, object]:
    if not optional_available(optional('pymysql')):
        raise RuntimeError('pymysql is required to run the quant daily cdc demo')
    trade_date = trade_date or _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    checkpoint_path = base_dir / 'snapshot_checkpoint.json'
    mysql_conn = None
    ddb_session = None
    ddb_enabled = _env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
    reset_ddb = _env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True)
    ddb_error = None
    try:
        mysql_conn = _connect_mysql_from_env()
        seed_date = datetime.strptime(trade_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        prev_rows, _ = _seed_mysql_snapshots(mysql_conn, TABLE_NAME, seed_date)
        store = FileCheckpointStore(str(checkpoint_path))
        store.save(CHECKPOINT_KEY, {'rows': prev_rows, 'updated_at': _ts_for(trade_date, 2)})

        if ddb_enabled and optional_available(DOLPHINDB):
            ddb_session = create_dolphindb_session(
                _env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
            if reset_ddb:
                _reset_dolphindb_tables(ddb_session)
        else:
            ddb_enabled = False

        spec = _build_quant_daily_cdc_pipeline(
            checkpoint_path=checkpoint_path, trade_date=trade_date
        )
        io_manager = _build_io_manager(
            mysql_conn=mysql_conn,
            ddb_session=ddb_session,
            base_dir=base_dir,
            ddb_enabled=ddb_enabled,
        )
        result = run_pipeline_with_io(spec, io_manager)
        expanded_zipper = result.datasets.get('zipper_expanded') or []
        return {
            'name': spec.name,
            'rows_in': len(result.datasets.get('daily_snapshot') or []),
            'cdc_events': len(result.datasets.get('cdc_events') or []),
            'zipper_rows': len(expanded_zipper),
            'sinks_written': {
                'zipper': (base_dir / 'a_share_daily_zipper.json').exists() or ddb_enabled,
                'checkpoint': (base_dir / 'cdc_checkpoint.json').exists(),
                'watermark': (base_dir / 'cdc_watermark.json').exists(),
            },
            'artifacts_dir': str(base_dir),
            'dolphindb': {'enabled': ddb_enabled, 'error': ddb_error},
        }
    finally:
        if mysql_conn is not None:
            closer = getattr(mysql_conn, 'close', None)
            if callable(closer):
                closer()
        if ddb_session is not None:
            closer = getattr(ddb_session, 'close', None)
            if callable(closer):
                closer()
        if not keep_artifacts:
            shutil.rmtree(str(base_dir), ignore_errors=True)


def _run_quant_daily_factor_ddb(*, trade_date: Optional[str] = None) -> Dict[str, object]:
    trade_date = trade_date or _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))
    base_dir, keep_artifacts = _resolve_artifacts_dir(trade_date)
    ddb_session = None
    ddb_enabled = _env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
    ddb_error = None
    try:
        run_context = build_run_context(
            trade_date=trade_date,
            run_id=f'run_{trade_date}_factor_ddb',
            frequency='1d',
            universe_id='CSI300',
            calendar_id='SSE',
            symbology_id='INTERNAL_V1',
        )
        as_of_ts = as_of_ts_from_context(run_context)
        if ddb_enabled and optional_available(DOLPHINDB):
            ddb_session = create_dolphindb_session(
                _env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
                user=_env('DI_EFFECT_IT_DOLPHINDB_USER'),
                password=_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
            )
        else:
            ddb_enabled = False

        factor_rows: List[FactorRow] = []
        if ddb_enabled and ddb_session is not None:
            ddb_result = _run_dolphindb_factor_script(
                ddb_session,
                script_path=DOS_PATH,
                trade_date=trade_date,
                as_of_ts=as_of_ts,
                source_table='a_share_daily_zipper',
                target_table='a_share_factor_daily',
            )
            if ddb_result:
                factor_rows = ddb_result
                _write_csv(base_dir / 'a_share_factor_daily.csv', factor_rows)
        return {
            'factor_rows': len(factor_rows),
            'factor_csv': (base_dir / 'a_share_factor_daily.csv').exists(),
            'dolphindb': {'enabled': ddb_enabled, 'error': ddb_error},
            'as_of_ts': as_of_ts,
            'artifacts_dir': str(base_dir),
        }
    finally:
        if ddb_session is not None:
            closer = getattr(ddb_session, 'close', None)
            if callable(closer):
                closer()
        if not keep_artifacts:
            shutil.rmtree(str(base_dir), ignore_errors=True)


@mutable
class _E2ERunState:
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


def _ensure_pymysql_available() -> None:
    if not optional_available(optional('pymysql')):
        raise RuntimeError('pymysql is required to run the quant daily e2e demo')


def _prepare_e2e_state() -> _E2ERunState:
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

    ddb_enabled = _env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False)
    reset_ddb = _env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True)
    ddb_session = None
    if ddb_enabled and optional_available(DOLPHINDB):
        ddb_session = create_dolphindb_session(
            _env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
            user=_env('DI_EFFECT_IT_DOLPHINDB_USER'),
            password=_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
        )
        if reset_ddb:
            _reset_dolphindb_tables(ddb_session)
    else:
        ddb_enabled = False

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


def _resolve_dos_script_path(script_registry_info: Mapping[str, object]) -> Path:
    dos_script_path = DOS_PATH
    for script in script_registry_info.get('scripts', []):
        if script.get('script.id') == 'quant_factor_daily':
            path_value = script.get('script.path')
            if path_value:
                dos_script_path = Path(str(path_value))
            break
    return dos_script_path


def _maybe_run_e2e_dolphindb_factor(
    *,
    state: _E2ERunState,
    script_path: Path,
    factor_rows: List[FactorRow],
) -> Tuple[List[FactorRow], Optional[str]]:
    if not (state.ddb_enabled and state.ddb_session is not None):
        return factor_rows, state.ddb_error
    ddb_error = state.ddb_error
    try:
        ddb_result = _run_dolphindb_factor_script(
            state.ddb_session,
            script_path=script_path,
            trade_date=state.trade_date,
            as_of_ts=state.as_of_ts,
            source_table='a_share_daily_zipper',
            target_table='a_share_factor_daily',
        )
        if ddb_result:
            factor_rows = ddb_result
            _write_csv(state.base_dir / 'a_share_factor_daily.csv', factor_rows)
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
        ddb_error = str(exc)
    return factor_rows, ddb_error


def _build_e2e_payload(*, state: _E2ERunState, parts: _E2EPayloadParts) -> Dict[str, object]:
    return {
        'name': parts.spec.name,
        'edges': parts.spec.edges,
        'mermaid': export_mermaid(parts.spec),
        'rows_in': len(parts.result.datasets.get('daily_snapshot') or []),
        'cdc_events': len(parts.result.datasets.get('cdc_events') or []),
        'zipper_rows': len(parts.expanded_zipper),
        'factor_rows': len(parts.factor_rows),
        'factor_stats': dict(parts.factor_stats),
        'quality_snapshot': dict(parts.quality_snapshot),
        'quality_factor': dict(parts.quality_factor),
        'as_of_ts': state.as_of_ts,
        'checkpoint': parts.result.datasets.get('cdc_checkpoint') or {},
        'watermark': parts.result.datasets.get('cdc_watermark') or {},
        'zipper_sample': parts.expanded_zipper[:3],
        'factor_sample': parts.factor_rows[:3],
        'sinks_written': {
            'zipper': (state.base_dir / 'a_share_daily_zipper.json').exists() or state.ddb_enabled,
            'factor_csv': (state.base_dir / 'a_share_factor_daily.csv').exists(),
            'checkpoint': (state.base_dir / 'cdc_checkpoint.json').exists(),
            'watermark': (state.base_dir / 'cdc_watermark.json').exists(),
            'quality_snapshot': (state.base_dir / 'quality_snapshot.json').exists(),
            'quality_factor': (state.base_dir / 'quality_factor.json').exists(),
        },
        'airflow_export': dict(parts.airflow_payload),
        'script_registry': dict(parts.script_registry_info),
        'dolphindb': {'enabled': state.ddb_enabled, 'error': parts.ddb_error},
        'artifacts_dir': str(state.base_dir),
    }


def _run_quant_daily_e2e() -> Dict[str, object]:
    _ensure_pymysql_available()
    state = _prepare_e2e_state()
    try:
        spec = _build_quant_daily_pipeline(
            checkpoint_path=state.checkpoint_path,
            trade_date=state.trade_date,
            run_context=state.run_context,
        )
        io_manager = _build_io_manager(
            mysql_conn=state.mysql_conn,
            ddb_session=state.ddb_session,
            base_dir=state.base_dir,
            ddb_enabled=state.ddb_enabled,
        )
        result = run_pipeline_with_io(spec, io_manager)
        expanded_zipper = result.datasets.get('zipper_expanded') or []
        factor_rows = result.datasets.get('factor_rows') or []
        factor_stats = result.datasets.get('factor_stats') or {}
        quality_snapshot = result.datasets.get('quality_snapshot') or {}
        quality_factor = result.datasets.get('quality_factor') or {}

        script_registry_info = _register_scripts(state.base_dir)
        dos_script_path = _resolve_dos_script_path(script_registry_info)
        airflow_payload = _export_airflow_payload(spec)
        factor_rows, ddb_error = _maybe_run_e2e_dolphindb_factor(
            state=state,
            script_path=dos_script_path,
            factor_rows=factor_rows,
        )

        parts = _E2EPayloadParts(
            spec=spec,
            result=result,
            expanded_zipper=expanded_zipper,
            factor_rows=factor_rows,
            factor_stats=factor_stats,
            quality_snapshot=quality_snapshot,
            quality_factor=quality_factor,
            airflow_payload=airflow_payload,
            script_registry_info=script_registry_info,
            ddb_error=ddb_error,
        )
        return _build_e2e_payload(state=state, parts=parts)
    finally:
        if state.mysql_conn is not None:
            closer = getattr(state.mysql_conn, 'close', None)
            if callable(closer):
                closer()
        if state.ddb_session is not None:
            closer = getattr(state.ddb_session, 'close', None)
            if callable(closer):
                closer()
        if not state.keep_artifacts:
            shutil.rmtree(str(state.base_dir), ignore_errors=True)


def _build_quant_daily_e2e_payload() -> Dict[str, object]:
    payload = _run_quant_daily_e2e()
    payload['steps'] = (
        'extract_mysql_snapshot',
        'quality_snapshot',
        'build_cdc',
        'select_events',
        'select_checkpoint',
        'select_watermark',
        'merge_zipper',
        'expand_zipper',
        'compute_factor',
        'select_factor_rows',
        'quality_factor',
        'select_factor_stats',
        'load_zipper_ddb',
        'load_factor_ddb',
        'load_factor_csv',
        'load_checkpoint',
        'load_watermark',
        'load_factor_stats',
        'load_quality_snapshot',
        'load_quality_factor',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = _build_quant_daily_e2e_payload()
    print('name:', payload['name'])
    print('rows_in:', payload['rows_in'])
    print('cdc_events:', payload['cdc_events'])
    print('zipper_rows:', payload['zipper_rows'])
    print('factor_rows:', payload['factor_rows'])
    print('sinks_written:', payload['sinks_written'])
    print('dolphindb:', payload['dolphindb'])
    print(payload['mermaid'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
