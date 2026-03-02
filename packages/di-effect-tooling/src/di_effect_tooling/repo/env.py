"""Repository integration environment helpers.

Responsibility: Resolve .env files and integration paths for repo scripts.
Usage: Call load_env_file/resolve_env_file in test or integration scripts.
Boundary: No network access; local filesystem I/O only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ensure_duckdb_path',
    'load_env_file',
    'resolve_env_file',
]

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


def resolve_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the integration env file path.

    Args:
        root (Path): Repository root.
        env_file (Optional[str]): Explicit env file override.

    Returns:
        Optional[Path]: Resolved env file path.
    """
    if env_file:
        return Path(env_file).expanduser().resolve()
    config_env = root / '.config' / 'env' / 'integration'
    candidate = config_env / '.env.integration.local'
    if candidate.exists():
        return candidate
    candidate = config_env / '.env.integration.example'
    if candidate.exists():
        return candidate
    candidate = root / '.env.integration.local'
    if candidate.exists():
        return candidate
    candidate = root / '.env.integration.example'
    if candidate.exists():
        return candidate
    return None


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

    Notes:
        Private helper.
    """
    try:
        from di_effect_stdlib.config.loaders.files import load_env_file_fallback
    except ImportError:
        return None
    return load_env_file_fallback(str(path))
