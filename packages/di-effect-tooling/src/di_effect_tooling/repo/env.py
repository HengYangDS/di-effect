"""Repository runtime environment helpers.

Responsibility: Resolve .env files and runtime env paths for repo scripts.
Usage: Call load_env_file/load_runtime_env/resolve_env_file/resolve_tools_env_file in repo scripts.
Boundary: No network access; local filesystem I/O only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.worktree_catalog import list_git_worktrees

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CONFIG_ENV_DIR_REL_PATH',
    'INTEGRATION_ENV_EXAMPLE_REL',
    'INTEGRATION_ENV_EXAMPLE_REL_PATH',
    'INTEGRATION_ENV_ENDPOINT_PORT_CONTRACTS',
    'INTEGRATION_ENV_LOCAL_REL',
    'INTEGRATION_ENV_LOCAL_REL_PATH',
    'INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS',
    'INTEGRATION_ENV_REL_DIR_PATH',
    'TOOLS_ENV_DATAHUB_KAFKA_CONTRACT',
    'TOOLS_ENV_EXAMPLE_REL',
    'TOOLS_ENV_EXAMPLE_REL_PATH',
    'TOOLS_ENV_ENDPOINT_PORT_CONTRACTS',
    'TOOLS_ENV_LOCAL_POINTER_KEYS',
    'TOOLS_ENV_LOCAL_REL',
    'TOOLS_ENV_LOCAL_REL_PATH',
    'TOOLS_ENV_SECTION_ORDER',
    'TOOLS_ENV_DAG_SECTION_ORDER',
    'TOOLS_ENV_REL_DIR_PATH',
    'ensure_duckdb_path',
    'load_env_file',
    'load_repo_env_values',
    'load_runtime_env',
    'resolve_env_file',
    'resolve_env_file_layers',
    'resolve_tools_env_cli_file',
    'resolve_tools_env_file',
]

# ============================================================================
# Types and Constants
# ============================================================================

CONFIG_ENV_DIR_REL_PATH = Path('.config') / 'env'

TOOLS_ENV_REL_DIR_PATH = CONFIG_ENV_DIR_REL_PATH / 'tools'
TOOLS_ENV_LOCAL_REL_PATH = TOOLS_ENV_REL_DIR_PATH / '.env.tools.local'
TOOLS_ENV_EXAMPLE_REL_PATH = TOOLS_ENV_REL_DIR_PATH / '.env.tools.example'

INTEGRATION_ENV_REL_DIR_PATH = CONFIG_ENV_DIR_REL_PATH / 'integration'
INTEGRATION_ENV_LOCAL_REL_PATH = INTEGRATION_ENV_REL_DIR_PATH / '.env.integration.local'
INTEGRATION_ENV_EXAMPLE_REL_PATH = INTEGRATION_ENV_REL_DIR_PATH / '.env.integration.example'

TOOLS_ENV_LOCAL_REL = TOOLS_ENV_LOCAL_REL_PATH.as_posix()
TOOLS_ENV_EXAMPLE_REL = TOOLS_ENV_EXAMPLE_REL_PATH.as_posix()
INTEGRATION_ENV_LOCAL_REL = INTEGRATION_ENV_LOCAL_REL_PATH.as_posix()
INTEGRATION_ENV_EXAMPLE_REL = INTEGRATION_ENV_EXAMPLE_REL_PATH.as_posix()
INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS = (
    'DI_EFFECT_IT_POSTGRES_DSN',
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MSSQL_DSN',
    'DI_EFFECT_IT_REDIS_URL',
    'DI_EFFECT_IT_KAFKA_BOOTSTRAP',
    'DI_EFFECT_IT_RABBITMQ_URL',
    'DI_EFFECT_IT_DOLPHINDB_URL',
)
INTEGRATION_ENV_ENDPOINT_PORT_CONTRACTS = (
    {
        'value_key': 'DI_EFFECT_IT_POSTGRES_DSN',
        'port_key': 'DI_EFFECT_IT_POSTGRES_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_MSSQL_DSN',
        'port_key': 'DI_EFFECT_IT_MSSQL_PORT',
        'type': 'mssql_dsn',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_REDIS_URL',
        'port_key': 'DI_EFFECT_IT_REDIS_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_KAFKA_BOOTSTRAP',
        'port_key': 'DI_EFFECT_IT_KAFKA_PORT',
        'type': 'host_port',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_RABBITMQ_URL',
        'port_key': 'DI_EFFECT_IT_RABBITMQ_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_IT_DOLPHINDB_URL',
        'port_key': 'DI_EFFECT_IT_DOLPHINDB_PORT',
        'type': 'host_port',
        'host': 'localhost',
    },
)

# .env.tools.example section ordering is the review/navigation SSOT.
_TOOLS_ENV_RUNTIME_FOUNDATION_SECTION_ORDER = (
    'Global Defaults (Optional)',
    'Autonomy Runtime (Docker-first)',
    'Agentic Toolchain Runtime (OpenSpec)',
    'MCP Shared Runtime (Optional)',
    'Temporal Runtime',
)
_TOOLS_ENV_SHARED_INTEGRATION_SECTION_ORDER = ('Shared Integration Connections',)
TOOLS_ENV_DAG_SECTION_ORDER = (
    'Airflow',
    'Dagster',
    'Prefect',
    'DolphinScheduler',
)
_TOOLS_ENV_DATA_METADATA_SECTION_ORDER = (
    'DBT',
    'DataHub',
    'Data Map',
    'Lineage (Marquez)',
)
_TOOLS_ENV_ANALYTICS_SECTION_ORDER = (
    'Metabase',
    'Superset',
    'Monitoring (Grafana)',
)
TOOLS_ENV_ENDPOINT_PORT_CONTRACTS = (
    {
        'value_key': 'AIRFLOW_API_BASE_URL',
        'port_key': 'AIRFLOW_HOST_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'PREFECT_UI_URL',
        'port_key': 'PREFECT_SERVER_PORT',
        'type': 'url',
        'host': 'localhost',
    },
    {
        'value_key': 'DI_EFFECT_OPENLINEAGE_URL',
        'port_key': 'MARQUEZ_API_HOST_PORT',
        'type': 'url',
        'host': 'localhost',
        'path': '/api/v1/lineage',
    },
    {
        'value_key': 'YOUTRACK_MCP_URL',
        'port_key': 'DI_EFFECT_YOUTRACK_PORT',
        'type': 'url',
        'host': 'localhost',
        'path': '/mcp',
    },
)
TOOLS_ENV_DATAHUB_KAFKA_CONTRACT = {
    'internal_port_key': 'DATAHUB_KAFKA_INTERNAL_PORT',
    'broker_port_key': 'DATAHUB_KAFKA_BROKER_PORT',
    'host_port_key': 'DATAHUB_KAFKA_BROKER_HOST_PORT',
    'bootstrap_key': 'DATAHUB_KAFKA_BOOTSTRAP_SERVER',
    'advertised_listeners_key': 'DATAHUB_KAFKA_ADVERTISED_LISTENERS',
    'internal_host': 'broker',
    'external_host': 'localhost',
}
_TOOLS_ENV_WORK_TRACKING_SECTION_ORDER = (
    'GitLab (Work-Tracking Single Master)',
    'YouTrack (Agentic Team Coordination)',
    'Work-Tracking Stability Gates (Optional)',
    'Cutover Stage Stability Gate (Optional)',
    'Cutover Stage Master-Switch Gate (Optional)',
)
TOOLS_ENV_SECTION_ORDER = (
    *_TOOLS_ENV_RUNTIME_FOUNDATION_SECTION_ORDER,
    *_TOOLS_ENV_SHARED_INTEGRATION_SECTION_ORDER,
    *TOOLS_ENV_DAG_SECTION_ORDER,
    *_TOOLS_ENV_DATA_METADATA_SECTION_ORDER,
    *_TOOLS_ENV_ANALYTICS_SECTION_ORDER,
    *_TOOLS_ENV_WORK_TRACKING_SECTION_ORDER,
)
TOOLS_ENV_LOCAL_POINTER_KEYS = (
    'DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE',
    'DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT_ENV_FILE',
    'DI_EFFECT_POLICY_WORK_TRACKING_OPS_ENV_FILE',
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ENV_FILE',
    'DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT_ENV_FILE',
)

# ============================================================================
# Public API
# ============================================================================


def load_env_file(path: Path) -> Dict[str, str]:
    """Load key-value pairs from a .env file.

    Args:
        path (Path): .env file path.

    Returns:
        Dict[str, str]: Parsed environment mapping.
    """
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    stdlib_values = _load_env_file_stdlib(path)
    if stdlib_values is not None:
        return stdlib_values
    for raw in read_text(path, encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def load_runtime_env(
    *,
    root: Path,
    base_env: Optional[Mapping[str, str]] = None,
    env_file: Optional[str] = None,
    no_env_file: bool = False,
    default_env_file: Optional[str] = None,
    require_existing_env_file: bool = False,
    resolver: Optional[
        Callable[[Path, Optional[str]], Optional[Union[Path, Tuple[Path, ...]]]]
    ] = None,
) -> Tuple[Dict[str, str], Optional[Path]]:
    """Merge resolved repo env file layers into one runtime env mapping.

    Args:
        root (Path): Repository root.
        base_env (Optional[Mapping[str, str]]): Existing runtime env mapping.
        env_file (Optional[str]): Explicit env file override.
        no_env_file (bool): Skip env file resolution and loading.
        default_env_file (Optional[str]): Canonical CLI default literal that should
            behave like implicit default resolution rather than an explicit override.
        require_existing_env_file (bool): Fail when an explicit override resolves to
            one or more missing env files.
        resolver (Optional[Callable[[Path, Optional[str]], Optional[Union[Path, Tuple[Path, ...]]]]]):
            Env-file resolution strategy; defaults to ``resolve_env_file``.
            Resolvers may return one path or layered paths applied in order.

    Returns:
        Tuple[Dict[str, str], Optional[Path]]: Merged env mapping and resolved env file path.

    Raises:
        ValueError: If an explicitly requested env file path cannot be resolved on disk.
    """
    env = _string_env_map(base_env)
    if no_env_file:
        return env, None
    resolve = resolver or resolve_env_file
    normalized_env_file = _normalize_env_file_override(env_file, default_value=default_env_file)
    requested_env_path = None
    if normalized_env_file:
        requested_env_path = _resolve_override_path(root, normalized_env_file)
    resolved = resolve(
        root,
        normalized_env_file,
    )
    resolved_paths = _normalize_resolved_env_paths(resolved)
    if require_existing_env_file and requested_env_path is not None:
        if not requested_env_path.exists():
            message = 'Env file not found: {0}'.format(requested_env_path)
            raise ValueError(message)
        for resolved_path in resolved_paths:
            if not resolved_path.exists():
                message = 'Env file not found: {0}'.format(resolved_path)
                raise ValueError(message)
    if not resolved_paths:
        return env, None
    for resolved_path in resolved_paths:
        env.update(load_env_file(resolved_path))
    return env, resolved_paths[-1]


def load_repo_env_values(root: Path) -> Dict[str, str]:
    """Load repo env defaults from portable repo env surfaces.

    Earlier files win so one key has one repo-level fallback contract:
    1. tools local env file
    2. tools example env file
    3. integration example env file

    Integration local overrides are intentionally excluded here. Entry points that need
    machine-local integration settings must opt in through ``load_runtime_env`` /
    ``resolve_env_file`` instead of leaking untracked local values into repo-wide defaults.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, str]: First-wins mapping of repo-level environment defaults.
    """
    values: Dict[str, str] = {}
    for env_path in _repo_env_candidate_paths(root):
        loaded = load_env_file(env_path)
        if not loaded:
            continue
        for key, value in loaded.items():
            if key not in values:
                values[key] = value
    return values


def resolve_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the integration env file path.

    Args:
        root (Path): Repository root.
        env_file (Optional[str]): Explicit env file override.

    Returns:
        Optional[Path]: Resolved env file path.
    """
    if env_file:
        return _resolve_override_path(root, env_file)
    candidate = root / INTEGRATION_ENV_LOCAL_REL_PATH
    if candidate.exists():
        return candidate
    candidate = root / INTEGRATION_ENV_EXAMPLE_REL_PATH
    if candidate.exists():
        return candidate
    return None


def resolve_env_file_layers(root: Path, env_file: Optional[str] = None) -> Tuple[Path, ...]:
    """Resolve integration env files in merge order.

    Local integration overrides are intentionally sparse. When the canonical local file is used,
    merge the tracked example first so missing keys still inherit portable defaults.

    Args:
        root (Path): Repository root.
        env_file (Optional[str]): Explicit env file override.

    Returns:
        Tuple[Path, ...]: Resolved env files applied in order.
    """
    example_path = (root / INTEGRATION_ENV_EXAMPLE_REL_PATH).resolve()
    local_path = (root / INTEGRATION_ENV_LOCAL_REL_PATH).resolve()
    if env_file:
        resolved = _resolve_override_path(root, env_file)
        if resolved == local_path:
            layers = []
            if example_path.is_file():
                layers.append(example_path)
            if local_path.is_file():
                layers.append(local_path)
            if layers:
                return tuple(layers)
        return (resolved,)

    layers = []
    if example_path.is_file():
        layers.append(example_path)
    if local_path.is_file():
        layers.append(local_path)
    return tuple(layers)


def resolve_tools_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the tools env file path.

    Args:
        root (Path): Repository root.
        env_file (Optional[str]): Explicit env file override.

    Returns:
        Optional[Path]: Resolved tools env file path.
    """
    if env_file:
        return _resolve_override_path(root, env_file)
    candidate = root / TOOLS_ENV_LOCAL_REL_PATH
    if candidate.exists():
        return candidate
    primary_local_candidate = _resolve_primary_tools_env_local_path(root)
    if primary_local_candidate is not None:
        return primary_local_candidate
    candidate = root / TOOLS_ENV_EXAMPLE_REL_PATH
    if candidate.exists():
        return candidate
    return None


def resolve_tools_env_cli_file(root: Path, env_file: Optional[str]) -> Optional[Path]:
    """Resolve a tools env CLI option using canonical default-selection semantics.

    Args:
        root (Path): Repository root.
        env_file (Optional[str]): CLI-provided env file override.

    Returns:
        Optional[Path]: Resolved tools env file path.
    """
    return resolve_tools_env_file(
        root,
        _normalize_env_file_override(env_file, default_value=TOOLS_ENV_LOCAL_REL),
    )


def ensure_duckdb_path(env: Dict[str, str], root: Path) -> None:
    """Ensure the DuckDB path is resolved and created if needed.

    Args:
        env (Dict[str, str]): Environment mapping to update.
        root (Path): Repository root.
    """
    path = env.get('DI_EFFECT_IT_DUCKDB_PATH')
    if not path:
        return
    duckdb_path = Path(path)
    if not duckdb_path.is_absolute():
        duckdb_path = (root / duckdb_path).resolve()
        env['DI_EFFECT_IT_DUCKDB_PATH'] = str(duckdb_path)
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    if duckdb_path.exists():
        return
    try:
        import duckdb  # type: ignore
    except ImportError:
        duckdb_path.touch()
        return
    duckdb.connect(str(duckdb_path)).close()


# ============================================================================
# Private Helpers
# ============================================================================


def _load_env_file_stdlib(path: Path) -> Optional[Dict[str, str]]:
    """Load .env via stdlib helpers when available.

    Args:
        path (Path): .env file path.

    Returns:
        Optional[Dict[str, str]]: Environment mapping when available.
    """
    try:
        from di_effect_stdlib.config.loaders.files import load_env_file_fallback
    except ImportError:
        return None
    return load_env_file_fallback(str(path))


def _resolve_override_path(root: Path, env_file: str) -> Path:
    """Resolve one explicit env-file override relative to repo root when needed.

    Args:
        root (Path): Repository root.
        env_file (str): Explicit env file override.

    Returns:
        Path: Absolute resolved env file path.
    """
    path = Path(str(env_file)).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (root / path).resolve()


def _normalize_env_file_override(
    env_file: Optional[str],
    *,
    default_value: Optional[str] = None,
) -> Optional[str]:
    """Normalize one env-file override while preserving resolver fallback semantics.

    Args:
        env_file (Optional[str]): User-provided env file override.
        default_value (Optional[str]): Canonical default literal that should
            map back to implicit resolution.

    Returns:
        Optional[str]: Normalized override, or ``None`` when resolver fallback
            semantics should apply.
    """
    text = str(env_file or '').strip()
    if not text:
        return None
    default_text = str(default_value or '').strip()
    if default_text and text == default_text:
        return None
    return text


def _normalize_resolved_env_paths(
    resolved: Optional[Union[Path, Tuple[Path, ...]]],
) -> Tuple[Path, ...]:
    """Normalize one resolver result into an ordered tuple of paths.

    Args:
        resolved (Optional[Union[Path, Tuple[Path, ...]]]): Resolver output to normalize.

    Returns:
        Tuple[Path, ...]: Ordered resolved env file paths.
    """
    if resolved is None:
        return ()
    if isinstance(resolved, Path):
        return (resolved,)
    return tuple(path for path in resolved if isinstance(path, Path))


def _repo_env_candidate_paths(root: Path) -> Tuple[Path, ...]:
    """Return portable repo env fallback files in precedence order.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[Path, ...]: Resolved candidate env file paths.
    """
    candidates = []
    local_tools_env = (root / TOOLS_ENV_LOCAL_REL_PATH).resolve()
    if local_tools_env.is_file():
        candidates.append(local_tools_env)
    else:
        primary_tools_env = _resolve_primary_tools_env_local_path(root)
        if primary_tools_env is not None and primary_tools_env not in candidates:
            candidates.append(primary_tools_env)
    for rel_path in (TOOLS_ENV_EXAMPLE_REL_PATH, INTEGRATION_ENV_EXAMPLE_REL_PATH):
        resolved = (root / rel_path).resolve()
        if resolved not in candidates:
            candidates.append(resolved)
    return tuple(candidates)


def _string_env_map(raw: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """Normalize one env mapping to string keys and values.

    Args:
        raw (Optional[Mapping[str, str]]): Source env mapping.

    Returns:
        Dict[str, str]: Mapping with string keys and values.
    """
    env: Dict[str, str] = {}
    if raw is None:
        return env
    for key, value in raw.items():
        env[str(key)] = str(value)
    return env


def _resolve_primary_tools_env_local_path(root: Path) -> Optional[Path]:
    """Return primary-worktree tools local env path when current worktree lacks one.

    Args:
        root (Path): Current worktree root.

    Returns:
        Optional[Path]: Primary worktree env-local path when it exists and differs from ``root``.
    """
    primary_root = _resolve_primary_worktree_root(root)
    if primary_root is None or _same_path(primary_root, root):
        return None
    candidate = (primary_root / TOOLS_ENV_LOCAL_REL_PATH).resolve()
    if candidate.is_file():
        return candidate
    return None


def _resolve_primary_worktree_root(root: Path) -> Optional[Path]:
    """Return the repository primary worktree root when Git worktree state is available.

    Args:
        root (Path): Current worktree root.

    Returns:
        Optional[Path]: Primary worktree root when Git worktree state can be resolved.
    """
    resolved_root = Path(root).resolve()
    git_marker = resolved_root / '.git'
    if not resolved_root.is_dir() or not git_marker.exists():
        return None
    try:
        worktrees = list_git_worktrees(resolved_root)
    except (OSError, RuntimeError, ValueError):
        return None
    for worktree in worktrees:
        if worktree.is_primary:
            return worktree.path.resolve()
    if worktrees:
        return worktrees[0].path.resolve()
    return None


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location.

    Args:
        left (Path): First path to compare.
        right (Path): Second path to compare.

    Returns:
        bool: True when both paths resolve to the same filesystem location.
    """
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
