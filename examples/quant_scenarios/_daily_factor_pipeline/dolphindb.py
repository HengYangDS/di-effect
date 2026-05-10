"""DolphinDB helpers for the quant daily factor example.

Responsibility: Handle DolphinDB env wiring and IO helpers.
Usage: Imported by pipeline, airflow, and e2e modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.text import read_text
from examples.quant_scenarios._daily_factor_pipeline.types import FactorRow
from examples.quant_scenarios._daily_factor_pipeline.types import Row
from examples.solutions.data_platform._shared._runtime_environment import REPO_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

DOLPHINDB = optional('dolphindb')
PANDAS = optional('pandas')
TEMPLATE_DIR = (
    REPO_ROOT
    / 'resources'
    / 'packs'
    / 'examples'
    / 'scripts'
    / 'ddb'
    / 'examples'
    / 'quant_scenarios'
)
ENSURE_TABLE_TEMPLATE = TEMPLATE_DIR / 'ensure_table.dos'
RESET_TABLE_TEMPLATE = TEMPLATE_DIR / 'reset_table.dos'

# ============================================================================
# Private Helpers
# ============================================================================


def _ddb_env_config() -> Dict[str, object]:
    """Return DolphinDB env config."""
    default_host = resolve_default_host()
    return {
        'enabled': get_env_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False),
        'reset': get_env_bool('DI_EFFECT_E2E_RESET_DOLPHINDB', default=True),
        'url': get_env('DI_EFFECT_IT_DOLPHINDB_URL', default=f'{default_host}:8848'),
        'user': get_env('DI_EFFECT_IT_DOLPHINDB_USER'),
        'password': get_env('DI_EFFECT_IT_DOLPHINDB_PASSWORD'),
    }


def _render_ddb_template(path: Path, **params: object) -> str:
    """Render a DolphinDB script template with placeholders."""
    template = read_text(path, encoding='utf-8')
    for key, value in params.items():
        template = template.replace(f'__{key.upper()}__', str(value))
    return template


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


def _ensure_ddb_table(
    session: object, database: str, table_name: str, schema: str
) -> Dict[str, object]:
    """Ensure ddb table."""
    spec = _ddb_schema_spec(schema)
    columns = '`' + '`'.join(spec['columns'])
    types = '[' + ', '.join(spec['types']) + ']'
    schema_expr = f'table(1:0, {columns}, {types})'
    script = _render_ddb_template(
        ENSURE_TABLE_TEMPLATE,
        database=database,
        table=table_name,
        schema_expr=schema_expr,
        partition_col=spec['partition_col'],
    )
    session.run(script)
    return spec


def _reset_ddb_table(session: object, database: str, table_name: str) -> None:
    """Reset DDB table."""
    script = _render_ddb_template(
        RESET_TABLE_TEMPLATE,
        database=database,
        table=table_name,
    )
    session.run(script)


def _reset_dolphindb_tables(session: object) -> None:
    """Reset dolphindb tables."""
    _reset_ddb_table(session, 'dfs://ods', 'a_share_daily_zipper')
    _reset_ddb_table(session, 'dfs://factor', 'a_share_factor_daily')


def _write_dolphindb(
    meta: Mapping[str, object],
    rows: List[Row],
    *,
    session: object,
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


def _run_dolphindb_factor_code(
    session: object,
    *,
    code_path: Union[str, Path],
    trade_date: str,
    as_of_ts: str,
    source_table: str,
    target_table: str,
) -> Optional[List[FactorRow]]:
    """Run dolphindb factor code."""
    _ensure_ddb_table(session, 'dfs://factor', target_table, 'factor')
    run_dolphindb_script(session, str(code_path), params={})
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
