"""DocOS control-plane shared helpers.

Responsibility: Provide common path and timestamp normalization for DocOS scripts.
Usage: Import in DocOS check/sync/rollout scripts.
Boundary: Pure helpers only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_repo_path',
    'utc_now_timestamp',
    'utc_today',
    'utc_today_iso',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_repo_path(root: Path, value: str) -> Path:
    """Resolve a potentially relative path from repository root.

    Args:
        root (Path): Repository root path.
        value (str): Path string (absolute or relative).

    Returns:
        Path: Absolute resolved path.
    """
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def utc_today() -> date:
    """Return current UTC calendar date.

    Returns:
        date: Current UTC date.
    """
    return datetime.now(timezone.utc).date()


def utc_today_iso() -> str:
    """Return current UTC date in ISO-8601 format.

    Returns:
        str: Date string in ``YYYY-MM-DD`` format.
    """
    return utc_today().isoformat()


def utc_now_timestamp() -> str:
    """Return current UTC timestamp in report-friendly format.

    Returns:
        str: Timestamp string in ``YYYY-MM-DDTHH:MM:SSZ`` format.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
