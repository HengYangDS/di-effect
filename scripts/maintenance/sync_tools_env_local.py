"""Sync tools environment local layout from the template while preserving local overrides."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_AUTH_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PORT_DEFAULT
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PORT_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TOKEN_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_URL_ENV
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_EXAMPLE_FILE = TOOLS_ENV_EXAMPLE_REL
DEFAULT_LOCAL_FILE = TOOLS_ENV_LOCAL_REL
LOCAL_TITLE = '# Tools Environment Local (gitignored)'
ENV_LINE_RE = re.compile(r'^([A-Z0-9_]+)=(.*)$')
PLACEHOLDER_SECRET = '__SET_ME__'
SQLITE_URL_PREFIX = 'sqlite:///'
STRUCTURAL_PATH_KEYS = (
    'SKILLS_DIR',
    'MEMORY_DB_PATH',
    'DI_EFFECT_IT_DUCKDB_PATH',
)
WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')
SERVICE_USER_MASTER_KEY = 'DI_EFFECT_TOOLS_SERVICE_USER'
SERVICE_PASSWORD_MASTER_KEY = 'DI_EFFECT_TOOLS_SERVICE_PASSWORD'
ADMIN_USER_MASTER_KEY = 'DI_EFFECT_TOOLS_ADMIN_USER'
ADMIN_PASSWORD_MASTER_KEY = 'DI_EFFECT_TOOLS_ADMIN_PASSWORD'
SERVICE_USER_KEYS = (
    'DI_EFFECT_IT_POSTGRES_USER',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_RABBITMQ_USER',
    'DI_EFFECT_IT_DOLPHINDB_USER',
    'DBT_POSTGRES_USER',
    'DATAHUB_DB_USER',
    'DATAHUB_CDC_USER',
    'MARQUEZ_DB_USER',
)
SERVICE_PASSWORD_KEYS = (
    'DI_EFFECT_IT_POSTGRES_PASSWORD',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_RABBITMQ_PASSWORD',
    'DI_EFFECT_IT_DOLPHINDB_PASSWORD',
    'DI_EFFECT_IT_DOLPHINDB_NEW_PASSWORD',
    'DI_EFFECT_IT_DOLPHINDB_BOOTSTRAP_PASSWORDS',
    'DBT_POSTGRES_PASSWORD',
    'DATAHUB_DB_PASSWORD',
    'DATAHUB_CDC_PASSWORD',
    'MARQUEZ_DB_PASSWORD',
)
ADMIN_USER_KEYS = (
    'AIRFLOW_ADMIN_USER',
    'SUPERSET_ADMIN_USER',
    'DOLPHINSCHEDULER_USER',
    'GRAFANA_ADMIN_USER',
)
ADMIN_PASSWORD_KEYS = (
    'AIRFLOW_ADMIN_PASSWORD',
    'SUPERSET_ADMIN_PASSWORD',
    'DOLPHINSCHEDULER_PASSWORD',
    'DOLPHINSCHEDULER_NEW_PASSWORD',
    'GRAFANA_ADMIN_PASSWORD',
)
PRIVILEGED_PASSWORD_KEYS = (
    'DI_EFFECT_IT_MYSQL_ROOT_PASSWORD',
    'DI_EFFECT_IT_MSSQL_SA_PASSWORD',
    'DATAHUB_DB_ROOT_PASSWORD',
)
SHARED_USERNAME_MIGRATION_SURFACES = (
    {
        'name': 'integration/postgres',
        'keys': ('DI_EFFECT_IT_POSTGRES_USER', 'DBT_POSTGRES_USER'),
        'state_path': 'var/tools/integration/postgres',
        'note': 'Postgres roles are first-init state; recreate the canonical role or reset this state before restart.',
    },
    {
        'name': 'integration/mysql',
        'keys': ('DI_EFFECT_IT_MYSQL_USER',),
        'state_path': 'var/tools/integration/mysql',
        'note': 'The MySQL bootstrap helper can create the canonical user on next start, so retained state usually remains usable.',
    },
    {
        'name': 'integration/rabbitmq',
        'keys': ('DI_EFFECT_IT_RABBITMQ_USER',),
        'state_path': 'var/tools/integration/rabbitmq',
        'note': 'RabbitMQ default users are first-init state; create the canonical user manually or reset this state before restart.',
    },
    {
        'name': 'integration/dolphindb',
        'keys': ('DI_EFFECT_IT_DOLPHINDB_USER',),
        'state_path': 'var/tools/integration/dolphindb',
        'note': 'Retained DolphinDB state may need bootstrap/manual reconciliation if it still expects the legacy user.',
    },
    {
        'name': 'datahub/mysql',
        'keys': ('DATAHUB_DB_USER', 'DATAHUB_CDC_USER'),
        'state_path': 'var/tools/datahub/mysql',
        'note': 'DataHub MySQL users may need reprovisioning or a state reset before restart.',
    },
    {
        'name': 'lineage/marquez-db',
        'keys': ('MARQUEZ_DB_USER',),
        'state_path': 'var/tools/lineage/marquez-db',
        'note': 'Marquez Postgres roles are first-init state; recreate the canonical role or reset this state before restart.',
    },
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync tools environment local structure from template while preserving local overrides.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    example_file: str = typer.Option(
        DEFAULT_EXAMPLE_FILE,
        '--example-file',
        help='Template env file path.',
    ),
    local_file: str = typer.Option(
        DEFAULT_LOCAL_FILE,
        '--local-file',
        help='Local env file path.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Write aligned content to local env file.',
    ),
    check: bool = typer.Option(
        False,
        '--check',
        help='Return non-zero when drift is detected.',
    ),
    promote_shared_usernames: bool = typer.Option(
        False,
        '--promote-shared-usernames',
        help='Rewrite shared master usernames to the canonical template defaults before alias derivation.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        example_file=example_file,
        local_file=local_file,
        apply=apply,
        check=check,
        promote_shared_usernames=promote_shared_usernames,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute env sync flow."""
    root = repo_root()
    example_path = (root / str(args.example_file)).resolve()
    local_path = (root / str(args.local_file)).resolve()

    if not example_path.is_file():
        emit_line(f'Example env file not found: {example_path}')
        return 1

    example_text = read_text(example_path, encoding='utf-8-sig')
    local_text = read_text(local_path, encoding='utf-8-sig') if local_path.is_file() else ''

    planned_text, metrics = _build_local_text(
        example_text=example_text,
        local_text=local_text,
        root=root,
        promote_shared_usernames=bool(args.promote_shared_usernames),
    )
    drift = planned_text != local_text

    emit_line(
        'Tools env sync metrics: keys={0} replaced={1} dropped_extras={2} drift={3}'.format(
            metrics['keys'],
            metrics['replaced'],
            metrics['dropped_extras'],
            'yes' if drift else 'no',
        )
    )
    if metrics['extras']:
        emit_line('Dropped extra local keys not present in template:')
        for key in metrics['extras']:
            emit_line(f'- {key}')
    if metrics['credential_impacts']:
        emit_line('Shared username migration surfaces affected by this rewrite:')
        for message in metrics['credential_impacts']:
            emit_line(f'- {message}')

    if not drift:
        emit_line('No changes needed; local env is already aligned.')
        return 0

    if not args.apply:
        emit_line('Drift detected. Re-run with --apply to rewrite local env.')
        return 1 if bool(args.check) else 0

    local_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(local_path, planned_text, encoding='utf-8', newline='\n')
    emit_line(f'Aligned local env written: {local_path}')
    return 0


def _build_local_text(
    *,
    example_text: str,
    local_text: str,
    root: Optional[Path] = None,
    promote_shared_usernames: bool = False,
) -> tuple:
    """Render local env from template structure while preserving local values."""
    example_lines = example_text.splitlines()
    example_values = _parse_env_values(example_lines)
    local_values = _parse_env_values(local_text.splitlines())
    baseline_values = _build_render_values(
        example_values=example_values,
        local_values=local_values,
        root=root,
        promote_shared_usernames=False,
    )
    render_values = _build_render_values(
        example_values=example_values,
        local_values=local_values,
        root=root,
        promote_shared_usernames=promote_shared_usernames,
    )
    rendered_lines: List[str] = []

    replaced = 0
    template_keys: List[str] = []
    for line in example_lines:
        match = ENV_LINE_RE.match(line)
        if not match:
            rendered_lines.append(line)
            continue
        key = match.group(1)
        default_value = match.group(2)
        value = render_values.get(key, default_value)
        if key in local_values and value != default_value:
            replaced += 1
        template_keys.append(key)
        rendered_lines.append(f'{key}={value}')

    if len(rendered_lines) > 1:
        rendered_lines[1] = LOCAL_TITLE

    extras = sorted(key for key in local_values if key not in set(template_keys))
    credential_impacts = _describe_credential_impacts(
        before_values=baseline_values,
        after_values=render_values,
    )
    rendered_text = '\n'.join(rendered_lines).rstrip('\n') + '\n'
    metrics = {
        'keys': len(template_keys),
        'replaced': replaced,
        'dropped_extras': len(extras),
        'extras': extras,
        'credential_impacts': credential_impacts,
    }
    return rendered_text, metrics


def _build_render_values(
    *,
    example_values: Dict[str, str],
    local_values: Dict[str, str],
    root: Optional[Path],
    promote_shared_usernames: bool,
) -> Dict[str, str]:
    """Resolve rendered values, including derived aliases that lower local-env churn."""
    values = dict(example_values)
    values.update(local_values)
    values.update(
        _derive_master_values(
            example_values=example_values,
            local_values=local_values,
            promote_shared_usernames=promote_shared_usernames,
        )
    )
    values.update(_derive_alias_values(example_values=example_values, values=values))
    values.update(
        _normalize_repo_structural_values(
            example_values=example_values,
            values=values,
            root=root,
        )
    )
    return values


def _normalize_repo_structural_values(
    *,
    example_values: Dict[str, str],
    values: Dict[str, str],
    root: Optional[Path],
) -> Dict[str, str]:
    """Normalize repo-local structural values to portable relative forms when safe."""
    if root is None:
        return {}

    normalized: Dict[str, str] = {}
    for key in STRUCTURAL_PATH_KEYS:
        value = _normalize_repo_structural_path_value(
            str(values.get(key, '') or '').strip(),
            example_value=str(example_values.get(key, '') or '').strip(),
            root=root,
        )
        if value is not None:
            normalized[key] = value

    database_url = str(values.get('DATABASE_URL', '') or '').strip()
    example_database_url = str(example_values.get('DATABASE_URL', '') or '').strip()
    memory_db_path = str(
        normalized.get('MEMORY_DB_PATH', values.get('MEMORY_DB_PATH', '')) or ''
    ).strip()
    normalized_database_url = _normalize_repo_structural_sqlite_url(
        database_url,
        example_value=example_database_url,
        memory_db_path=memory_db_path,
        root=root,
    )
    if normalized_database_url is not None:
        normalized['DATABASE_URL'] = normalized_database_url
    return normalized


def _normalize_repo_structural_sqlite_url(
    value: str,
    *,
    example_value: str,
    memory_db_path: str,
    root: Path,
) -> Optional[str]:
    """Normalize repo-local sqlite URLs when they reference repo-managed paths."""
    raw = str(value or '').strip()
    if not raw.startswith(SQLITE_URL_PREFIX):
        return None
    example_path = ''
    if str(example_value or '').strip().startswith(SQLITE_URL_PREFIX):
        example_path = str(example_value)[len(SQLITE_URL_PREFIX) :]
    normalized_path = _normalize_repo_structural_path_value(
        raw[len(SQLITE_URL_PREFIX) :],
        example_value=example_path,
        root=root,
    )
    if normalized_path is None:
        return None
    normalized_memory_path = _normalize_repo_structural_path_value(
        memory_db_path,
        example_value=example_path,
        root=root,
    )
    if normalized_memory_path is not None and _normalize_relative_path_token(
        normalized_path
    ) == _normalize_relative_path_token(normalized_memory_path):
        normalized_path = normalized_memory_path
    return SQLITE_URL_PREFIX + normalized_path


def _normalize_repo_structural_path_value(
    value: str,
    *,
    example_value: str,
    root: Path,
) -> Optional[str]:
    """Normalize one repo-local structural path when it stays within the repo."""
    raw = str(value or '').strip()
    if not raw:
        return None
    relative_value = _repo_relative_from_absolute(raw, root=root)
    if relative_value is not None:
        return _render_relative_path_style(relative_value, example_value=example_value)
    if _is_absolute_path_value(raw):
        return raw
    return _render_relative_path_style(raw, example_value=example_value)


def _render_relative_path_style(value: str, *, example_value: str) -> str:
    """Render one relative path using the template's slash/prefix style."""
    normalized = _normalize_relative_path_token(value)
    if not normalized:
        return normalized
    if str(example_value or '').strip().startswith('./'):
        return './' + normalized
    return normalized


def _normalize_relative_path_token(value: str) -> str:
    """Normalize one relative path token for portable local env rendering."""
    normalized = str(value or '').strip().replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized


def _repo_relative_from_absolute(value: str, *, root: Path) -> Optional[str]:
    """Return repo-relative suffix when an absolute path lives under the repo root."""
    absolute = str(value or '').strip().replace('\\', '/')
    root_text = str(root.resolve()).strip().replace('\\', '/')
    if not absolute or not root_text:
        return None
    absolute_key = absolute.lower()
    root_key = root_text.lower()
    if absolute_key == root_key:
        return ''
    prefix = root_text.rstrip('/') + '/'
    prefix_key = prefix.lower()
    if absolute_key.startswith(prefix_key):
        return absolute[len(prefix) :]
    return None


def _is_absolute_path_value(value: str) -> bool:
    """Return whether one path token is absolute on Windows, POSIX, or UNC."""
    token = str(value or '').strip()
    if not token:
        return False
    if token.startswith(('\\\\', '//', '/')):
        return True
    return WINDOWS_ABSOLUTE_PATH_RE.match(token) is not None


def _derive_master_values(
    *,
    example_values: Dict[str, str],
    local_values: Dict[str, str],
    promote_shared_usernames: bool,
) -> Dict[str, str]:
    """Backfill shared credential masters from legacy per-service keys when needed."""
    service_user = _resolve_master_value(
        master_key=SERVICE_USER_MASTER_KEY,
        candidate_keys=SERVICE_USER_KEYS,
        example_values=example_values,
        local_values=local_values,
    )
    admin_user = _resolve_master_value(
        master_key=ADMIN_USER_MASTER_KEY,
        candidate_keys=ADMIN_USER_KEYS,
        example_values=example_values,
        local_values=local_values,
    )
    if promote_shared_usernames:
        service_user = (
            str(example_values.get(SERVICE_USER_MASTER_KEY, '') or '').strip() or service_user
        )
        admin_user = str(example_values.get(ADMIN_USER_MASTER_KEY, '') or '').strip() or admin_user
    return {
        SERVICE_USER_MASTER_KEY: service_user,
        SERVICE_PASSWORD_MASTER_KEY: _resolve_master_value(
            master_key=SERVICE_PASSWORD_MASTER_KEY,
            candidate_keys=SERVICE_PASSWORD_KEYS,
            example_values=example_values,
            local_values=local_values,
        ),
        ADMIN_USER_MASTER_KEY: admin_user,
        ADMIN_PASSWORD_MASTER_KEY: _resolve_master_value(
            master_key=ADMIN_PASSWORD_MASTER_KEY,
            candidate_keys=(*PRIVILEGED_PASSWORD_KEYS, *ADMIN_PASSWORD_KEYS),
            example_values=example_values,
            local_values=local_values,
        ),
    }


def _resolve_master_value(
    *,
    master_key: str,
    candidate_keys: Sequence[str],
    example_values: Dict[str, str],
    local_values: Dict[str, str],
) -> str:
    """Resolve the master value from local input, legacy keys, then template defaults."""
    explicit_local = str(local_values.get(master_key, '') or '').strip()
    if explicit_local:
        return explicit_local
    local_candidate = _pick_preferred_value(local_values, candidate_keys)
    if local_candidate:
        return local_candidate
    explicit_example = str(example_values.get(master_key, '') or '').strip()
    if explicit_example:
        return explicit_example
    return _pick_preferred_value(example_values, candidate_keys)


def _pick_preferred_value(values: Dict[str, str], candidate_keys: Sequence[str]) -> str:
    """Pick the first non-placeholder value, falling back to the first non-empty value."""
    fallback = ''
    for key in candidate_keys:
        value = str(values.get(key, '') or '').strip()
        if not value:
            continue
        if not fallback:
            fallback = value
        if value != PLACEHOLDER_SECRET:
            return value
    return fallback


def _derive_alias_values(
    *,
    example_values: Dict[str, str],
    values: Dict[str, str],
) -> Dict[str, str]:
    """Render authoritative aliases from the shared local-dev inputs."""
    service_user = str(values.get(SERVICE_USER_MASTER_KEY, '') or '').strip()
    service_password = str(values.get(SERVICE_PASSWORD_MASTER_KEY, '') or '').strip()
    admin_user = str(values.get(ADMIN_USER_MASTER_KEY, '') or '').strip()
    admin_password = str(values.get(ADMIN_PASSWORD_MASTER_KEY, '') or '').strip()
    default_host = str(
        values.get('DI_EFFECT_DEFAULT_HOST')
        or example_values.get('DI_EFFECT_DEFAULT_HOST')
        or 'localhost'
    ).strip()
    postgres_db = str(
        values.get('DI_EFFECT_IT_POSTGRES_DB')
        or example_values.get('DI_EFFECT_IT_POSTGRES_DB')
        or 'db'
    ).strip()
    postgres_port = str(
        values.get('DI_EFFECT_IT_POSTGRES_PORT')
        or example_values.get('DI_EFFECT_IT_POSTGRES_PORT')
        or '5432'
    ).strip()
    rabbitmq_port = str(
        values.get('DI_EFFECT_IT_RABBITMQ_PORT')
        or example_values.get('DI_EFFECT_IT_RABBITMQ_PORT')
        or '5672'
    ).strip()
    mssql_port = str(
        values.get('DI_EFFECT_IT_MSSQL_PORT')
        or example_values.get('DI_EFFECT_IT_MSSQL_PORT')
        or '1433'
    ).strip()
    airflow_host_port = str(
        values.get('AIRFLOW_HOST_PORT') or example_values.get('AIRFLOW_HOST_PORT') or '8084'
    ).strip()
    prefect_port = str(
        values.get('PREFECT_SERVER_PORT') or example_values.get('PREFECT_SERVER_PORT') or '4200'
    ).strip()
    marquez_host_port = str(
        values.get('MARQUEZ_API_HOST_PORT') or example_values.get('MARQUEZ_API_HOST_PORT') or '5000'
    ).strip()
    youtrack_port = str(
        values.get('DI_EFFECT_YOUTRACK_PORT')
        or example_values.get('DI_EFFECT_YOUTRACK_PORT')
        or str(YOUTRACK_PORT_DEFAULT)
    ).strip()
    kafka_port = str(
        values.get('DI_EFFECT_IT_KAFKA_PORT')
        or example_values.get('DI_EFFECT_IT_KAFKA_PORT')
        or '9092'
    ).strip()
    datahub_internal_port = str(
        values.get('DATAHUB_KAFKA_INTERNAL_PORT')
        or example_values.get('DATAHUB_KAFKA_INTERNAL_PORT')
        or '29092'
    ).strip()
    datahub_broker_port = str(
        example_values.get('DATAHUB_KAFKA_BROKER_PORT')
        or values.get('DATAHUB_KAFKA_BROKER_PORT')
        or '9092'
    ).strip()
    datahub_host_port = str(
        values.get('DATAHUB_KAFKA_BROKER_HOST_PORT')
        or example_values.get('DATAHUB_KAFKA_BROKER_HOST_PORT')
        or '9093'
    ).strip()
    datahub_db_host = str(
        values.get('DATAHUB_DB_HOST') or example_values.get('DATAHUB_DB_HOST') or 'mysql'
    ).strip()
    datahub_db_port = str(
        values.get('DATAHUB_DB_PORT') or example_values.get('DATAHUB_DB_PORT') or '3306'
    ).strip()
    datahub_db_name = str(
        values.get('DATAHUB_DB_NAME') or example_values.get('DATAHUB_DB_NAME') or 'datahub'
    ).strip()
    youtrack_token = str(values.get('DI_EFFECT_YOUTRACK_TOKEN', '') or '').strip()

    derived: Dict[str, str] = {}
    for key in SERVICE_USER_KEYS:
        derived[key] = service_user
    for key in SERVICE_PASSWORD_KEYS:
        derived[key] = service_password
    for key in ADMIN_USER_KEYS:
        derived[key] = admin_user
    for key in (*ADMIN_PASSWORD_KEYS, *PRIVILEGED_PASSWORD_KEYS):
        derived[key] = admin_password

    derived['DI_EFFECT_IT_POSTGRES_DSN'] = (
        f'postgres://{service_user}:{service_password}@postgres:{postgres_port}/{postgres_db}'
    )
    derived['DI_EFFECT_IT_RABBITMQ_URL'] = (
        f'amqp://{service_user}:{service_password}@rabbitmq:{rabbitmq_port}'
    )
    derived['DI_EFFECT_IT_MSSQL_DSN'] = (
        'Driver=ODBC Driver 17 for SQL Server;'
        f'Server=mssql,{mssql_port};'
        'Database=db;'
        f'UID=sa;PWD={admin_password}'
    )
    derived['DI_EFFECT_IT_KAFKA_ADVERTISE_ADDR'] = f'PLAINTEXT://{default_host}:{kafka_port}'
    derived['AIRFLOW_DB_URL'] = (
        f'postgresql+psycopg2://{service_user}:{service_password}@postgres:{postgres_port}/{postgres_db}'
    )
    derived['AIRFLOW_API_BASE_URL'] = f'http://{default_host}:{airflow_host_port}'
    derived['PREFECT_UI_URL'] = f'http://{default_host}:{prefect_port}'
    derived['DATAHUB_KAFKA_BROKER_PORT'] = datahub_broker_port
    derived['DATAHUB_KAFKA_BOOTSTRAP_SERVER'] = f'broker:{datahub_internal_port}'
    derived['DATAHUB_KAFKA_ADVERTISED_LISTENERS'] = (
        f'PLAINTEXT://broker:{datahub_internal_port},'
        f'PLAINTEXT_HOST://{default_host}:{datahub_host_port}'
    )
    derived['DATAHUB_DB_JDBC_URL'] = (
        f'jdbc:mysql://{datahub_db_host}:{datahub_db_port}/{datahub_db_name}'
        '?verifyServerCertificate=false&useSSL=true&useUnicode=yes&characterEncoding=UTF-8'
    )
    derived['DI_EFFECT_OPENLINEAGE_URL'] = (
        f'http://{default_host}:{marquez_host_port}/api/v1/lineage'
    )
    derived.update(
        _derive_youtrack_alias_values(
            default_host=default_host,
            youtrack_port=youtrack_port,
            youtrack_token=youtrack_token,
        )
    )
    return derived


def _derive_youtrack_alias_values(
    *,
    default_host: str,
    youtrack_port: str,
    youtrack_token: str,
) -> Dict[str, str]:
    """Resolve canonical YouTrack alias values through the shared typed env config."""
    config = resolve_youtrack_env_config(
        {
            YOUTRACK_URL_ENV: f'http://{default_host}:{youtrack_port}',
            YOUTRACK_PORT_ENV: str(youtrack_port),
            YOUTRACK_TOKEN_ENV: str(youtrack_token),
            YOUTRACK_MCP_AUTH_ENV: f'Bearer {youtrack_token}',
        },
        merge_source_env=False,
    )
    return {
        'YOUTRACK_MCP_URL': str(config.mcp_url or ''),
        'YOUTRACK_MCP_AUTH_HEADER': str(config.auth_header or ''),
    }


def _describe_credential_impacts(
    *,
    before_values: Dict[str, str],
    after_values: Dict[str, str],
) -> List[str]:
    """Describe stateful surfaces affected by a shared-username rewrite."""
    messages: List[str] = []
    for surface in SHARED_USERNAME_MIGRATION_SURFACES:
        before_user = _pick_preferred_value(before_values, surface['keys'])
        after_user = _pick_preferred_value(after_values, surface['keys'])
        if not before_user or not after_user or before_user == after_user:
            continue
        messages.append(
            '{name}: {before} -> {after}. State: {state_path}. {note}'.format(
                name=surface['name'],
                before=before_user,
                after=after_user,
                state_path=surface['state_path'],
                note=surface['note'],
            )
        )
    return messages


def _parse_env_values(lines: Sequence[str]) -> Dict[str, str]:
    """Parse KEY=VALUE lines from local env."""
    values: Dict[str, str] = {}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        match = ENV_LINE_RE.match(line)
        if match:
            values[match.group(1)] = match.group(2)
    return values


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
