"""Cache path resolution primitives.

Responsibility: Interpret explicit cache path text against the canonical cache root.
Usage: Import from cache runtime helpers and policy preflight cache bindings.
Boundary: Path text resolution only; cache payload IO and fingerprint matching live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT_ENV = 'DI_EFFECT_REPO_ROOT'

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_base_root(root: Path, *, env: Mapping[str, str] | None = None) -> Path:
    """Resolve the root that owns relative cache path values."""
    resolved_root = root.resolve()
    raw_root = str((env or os.environ).get(REPO_ROOT_ENV, '') or '').strip()
    if raw_root:
        declared_root = Path(raw_root).expanduser().resolve()
        if _path_belongs_to_root(resolved_root, declared_root):
            return declared_root
    return resolved_root


def resolve_cache_path_value(
    *, root: Path, value: str | None, env: Mapping[str, str] | None = None
) -> Path | None:
    """Resolve one explicit cache path value with canonical-root relative semantics."""
    raw = str(value or '').strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (resolve_cache_base_root(root, env=env) / path).resolve()


# ============================================================================
# Private Helpers
# ============================================================================


def _path_belongs_to_root(path: Path, root: Path) -> bool:
    if path == root:
        return True
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True
