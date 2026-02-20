"""Shared TOML loader via the compat boundary."""

# ============================================================================
# Imports
# ============================================================================

import sys
from functools import lru_cache
from types import ModuleType

from ._script_utils import package_src_paths
from ._script_utils import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'tomllib',
]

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


@lru_cache(maxsize=1)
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


tomllib = _resolve_tomllib()
