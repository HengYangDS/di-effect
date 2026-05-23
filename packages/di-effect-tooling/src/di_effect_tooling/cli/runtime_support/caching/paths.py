"""Cache path resolution primitives.

Responsibility: Interpret explicit cache path text against a repository root.
Usage: Import from cache runtime helpers and policy preflight cache bindings.
Boundary: Path text resolution only; cache payload IO and fingerprint matching live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_path_value(*, root: Path, value: str | None) -> Path | None:
    """Resolve one explicit cache path value with repo-root relative semantics."""
    raw = str(value or '').strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (root / path).resolve()
