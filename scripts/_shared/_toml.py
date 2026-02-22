"""Shared TOML loader via the compat boundary."""

# ============================================================================
# Imports
# ============================================================================

import sys
from functools import lru_cache
from pathlib import Path
from types import ModuleType

from scripts._shared._text_io import read_text

from ._script_utils import package_src_paths
from ._script_utils import repo_root

try:
    from di_effect_compat.cache import cache
except ImportError:
    cache = lru_cache(maxsize=None)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_toml',
    'load_toml_checked',
]

# ============================================================================
# Public API
# ============================================================================


def load_toml(path: 'Path', *, encoding: str = 'utf-8-sig') -> dict:
    """Load TOML from path."""
    return _tomllib.loads(read_text(path, encoding=encoding))


def load_toml_checked(path: 'Path', *, context: str = '') -> dict:
    """Load TOML and wrap parsing errors."""
    try:
        return load_toml(path)
    except (OSError, TypeError, ValueError) as exc:
        prefix = f'{context}: ' if context else ''
        raise ValueError(f'{prefix}Failed to parse {path}: {exc}') from exc


# ============================================================================
# Helpers
# ============================================================================


def _ensure_repo_pythonpath() -> None:
    """Ensure repo pythonpath."""
    root = repo_root()
    for src_path in package_src_paths(root):
        path_value = str(src_path)
        if path_value not in sys.path:
            sys.path.insert(0, path_value)


@cache
def _resolve_tomllib() -> ModuleType:
    """Resolve tomllib."""
    try:
        from di_effect_compat.toml import tomllib as compat_tomllib
    except ImportError:
        _ensure_repo_pythonpath()
        try:
            from di_effect_compat.toml import tomllib as compat_tomllib
        except ImportError as exc:  # pragma: no cover - missing compat boundary
            raise SystemExit('di_effect_compat.toml is required to parse TOML files') from exc
    return compat_tomllib


# ============================================================================
# Module State
# ============================================================================

_tomllib = _resolve_tomllib()
