"""Runtime env assembly helpers.

Responsibility: Assemble runtime env mappings from resolved env-file selections.
Usage: Import runtime env assembly helpers from di_effect_tooling.repo.env.assembly.
Boundary: No env-file path policy beyond delegated resolution helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_tooling.repo.env.files import load_env_file
from di_effect_tooling.repo.env.files import string_env_map
from di_effect_tooling.repo.env.resolution import normalize_env_file_override
from di_effect_tooling.repo.env.resolution import normalize_resolved_env_paths
from di_effect_tooling.repo.env.resolution import resolve_env_file
from di_effect_tooling.repo.env.resolution import resolve_override_path

# ============================================================================
# Public API
# ============================================================================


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
    """Merge resolved repo env file layers into one runtime env mapping."""
    env = string_env_map(base_env)
    if no_env_file:
        return env, None
    resolve = resolver or resolve_env_file
    normalized_env_file = normalize_env_file_override(
        env_file,
        default_value=default_env_file,
    )
    requested_env_path = None
    if normalized_env_file:
        requested_env_path = resolve_override_path(root, normalized_env_file)
    resolved = resolve(
        root,
        normalized_env_file,
    )
    resolved_paths = normalize_resolved_env_paths(resolved)
    if require_existing_env_file and requested_env_path is not None:
        if not requested_env_path.exists():
            message = f'Env file not found: {requested_env_path}'
            raise ValueError(message)
        for resolved_path in resolved_paths:
            if not resolved_path.exists():
                message = f'Env file not found: {resolved_path}'
                raise ValueError(message)
    if not resolved_paths:
        return env, None
    for resolved_path in resolved_paths:
        env.update(load_env_file(resolved_path))
    return env, resolved_paths[-1]


def ensure_duckdb_path(env: Dict[str, str], root: Path) -> None:
    """Ensure the DuckDB path is resolved and created if needed."""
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
        duckdb = importlib.import_module('duckdb')
    except ImportError:
        duckdb_path.touch()
        return
    duckdb.connect(str(duckdb_path)).close()
