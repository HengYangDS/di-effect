"""Shared exception helpers.

Responsibility: Provide internal helpers for exception context so call sites stay consistent.
Usage: Internal-only; used by exception types.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional
from typing import Sequence

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.identity import key_kind

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _build_context(
    dep_key: Optional[DepKey],
    path: Sequence[DepKey],
    registry_version: Optional[int],
    scope: Optional[str],
    cycle: Optional[Sequence[DepKey]],
    suggestions: Sequence[str],
    lazy: Optional[bool] = None,
) -> Dict[str, Any]:
    """Build structured context payload for framework errors.

    Args:
        dep_key (Optional[DepKey]): Dependency key associated with the error.
        path (Sequence[DepKey]): Dependency path active when the error occurred.
        registry_version (Optional[int]): Registry version tied to the failure.
        scope (Optional[str]): Scope name associated with the failure.
        cycle (Optional[Sequence[DepKey]]): Dependency cycle when one exists.
        suggestions (Sequence[str]): Suggested follow-up actions for callers.
        lazy (Optional[bool]): Whether lazy resolution participated in the failure.

    Returns:
        Dict[str, Any]: Structured error context payload.
    """
    context = {
        'key': key_id(dep_key) if dep_key is not None else None,
        'key_type': key_kind(dep_key) if dep_key is not None else None,
        'path': [key_id(item) for item in path],
        'registry_version': registry_version,
        'scope': scope,
        'cycle': [key_id(item) for item in cycle] if cycle else None,
        'suggestions': list(suggestions),
    }
    if lazy is not None:
        context['lazy'] = lazy
    return context
