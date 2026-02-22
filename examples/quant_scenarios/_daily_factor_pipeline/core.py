"""Core helpers for the quant daily factor pipeline example.

Responsibility: Shared helpers and constants for the quant daily pipeline example.
Usage: Imported by example pipeline/airflow/e2e modules.
Boundary: Example-only; do not reuse as library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import random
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

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.cdc.events import parse_ts
from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_dataeng.checks import resolve_quality_checks
from di_effect_dataeng.csv_utils import write_csv_rows
from di_effect_dataeng.quality.core import run_quality_checks
from di_effect_db.dolphindb.client import create_dolphindb_session
from di_effect_db.dolphindb.client import run_dolphindb_script
from di_effect_db.mysql import create_mysql_connection
from di_effect_db.sql import read_sql_file
from di_effect_orchestration.xcom import safe_path_component
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.loaders.files import load_env_file_fallback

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


def _load_env_file(path: Path) -> bool:
    """Load env file."""
    if not path.is_file():
        return False
    values = load_env_file_fallback(str(path))
    if not values:
        return False
    loaded = False
    for key, value in values.items():
        if not key or key in os.environ:
            continue
        if value is None:
            continue
        os.environ[key] = value
        loaded = True
    return loaded


def _ensure_integration_env(keys: Sequence[str]) -> None:
    """Ensure integration env."""
    if all(get_env(key, default=None) for key in keys):
        return
    for candidate in ENV_FALLBACK_FILES:
        if candidate.is_file():
            _load_env_file(candidate)
            if all(get_env(key, default=None) for key in keys):
                return
    missing = [key for key in keys if not get_env(key, default=None)]
    if missing:
        raise RuntimeError(f'Missing required env: {", ".join(missing)}')


def _resolve_artifacts_dir(trade_date: str) -> Tuple[Path, bool]:
    """Resolve artifacts dir."""
    base = get_env('DI_EFFECT_E2E_ARTIFACTS_DIR')
    if not base:
        base = str(DEFAULT_E2E_ARTIFACTS_DIR)
    path = Path(base) / trade_date
    path.mkdir(parents=True, exist_ok=True)
    keep = get_env_bool('DI_EFFECT_E2E_KEEP_ARTIFACTS', default=False)
    return path, keep


def _resolve_airflow_trade_date(default: Optional[str] = None) -> str:
    """Resolve airflow trade date."""
    override = get_env('DI_EFFECT_E2E_TRADE_DATE')
    if override:
        return override.strip()[:10]
    for key in ('AIRFLOW_CTX_LOGICAL_DATE', 'AIRFLOW_CTX_EXECUTION_DATE', 'AIRFLOW_CTX_DS'):
        raw = get_env(key)
        if raw:
            return raw.strip()[:10]
    if default:
        return default
    return _trade_date(datetime(2026, 1, 2, tzinfo=timezone.utc))


def _resolve_airflow_run_id(context: Mapping[str, object]) -> str:
    """Resolve airflow run ID."""
    for key in ('AIRFLOW_CTX_DAG_RUN_ID',):
        raw = get_env(key)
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
    raw = get_env('AIRFLOW_CTX_TRY_NUMBER')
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
    host = get_env('DI_EFFECT_IT_MYSQL_HOST')
    if not host:
        raise RuntimeError('DI_EFFECT_IT_MYSQL_HOST is required')
    user = get_env('DI_EFFECT_IT_MYSQL_USER')
    password = get_env('DI_EFFECT_IT_MYSQL_PASSWORD')
    database = get_env('DI_EFFECT_IT_MYSQL_DATABASE')
    port_raw = get_env('DI_EFFECT_IT_MYSQL_PORT')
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


def _ddb_env_config() -> Dict[str, object]:
    """Return DolphinDB env config."""
    return {
        'enabled': get_env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False),
        'reset': get_env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True),
        'url': get_env('DI_EFFECT_IT_DOLPHINDB_URL') or 'localhost:8848',
        'user': get_env('DI_EFFECT_IT_DOLPHINDB_USER'),
        'password': get_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
    }


def _connect_dolphindb_from_env(*, enabled: Optional[bool] = None) -> Tuple[Optional[object], bool]:
    """Connect DolphinDB from env config."""
    config = _ddb_env_config()
    if enabled is None:
        enabled = bool(config['enabled'])
    if not enabled or not optional_available(DOLPHINDB):
        return None, False
    session = create_dolphindb_session(
        str(config['url']),
        user=config['user'],
        password=config['password'],
    )
    return session, True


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


