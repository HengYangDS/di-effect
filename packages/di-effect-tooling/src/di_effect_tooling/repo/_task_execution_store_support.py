"""Task-execution store support helpers.

Responsibility: Provide small shared helpers for task-execution store internals.
Usage: Import only from sibling task-execution store modules inside repo tooling.
Boundary: Helper logic only; no registry mutation or locking policy decisions.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_resolution_root(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
) -> Path:
    """Return one concrete root for runtime-path resolution.

    Args:
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.

    Returns:
        Path: Concrete path passed into runtime resolution.
    """
    candidate = current_root or root or Path.cwd()
    return Path(candidate).resolve()


def _coerce_object_dict(raw: object) -> Dict[str, object]:
    """Return one string-keyed object dictionary.

    Args:
        raw (object): Candidate mapping payload.

    Returns:
        Dict[str, object]: String-keyed mapping, or an empty dictionary.
    """
    if not isinstance(raw, dict):
        return {}
    normalized: Dict[str, object] = {}
    for key, value in raw.items():
        normalized[str(key)] = value
    return normalized
