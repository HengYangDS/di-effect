"""Structured context helpers for framework exceptions.

Responsibility: Build consistent error context payloads for dependency and scope failures.
Usage: Import from concrete exception types that need structured diagnostic context.
Boundary: No logging or error class definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import Any

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.identity import key_kind

# ============================================================================
# Public API
# ============================================================================


def build_error_context(
    dep_key: DepKey | None,
    path: Sequence[DepKey],
    registry_version: int | None,
    scope: str | None,
    cycle: Sequence[DepKey] | None,
    suggestions: Sequence[str],
    lazy: bool | None = None,
) -> dict[str, Any]:
    """Build a structured context payload for framework errors."""
    context = {
        "key": key_id(dep_key) if dep_key is not None else None,
        "key_type": key_kind(dep_key) if dep_key is not None else None,
        "path": [key_id(item) for item in path],
        "registry_version": registry_version,
        "scope": scope,
        "cycle": [key_id(item) for item in cycle] if cycle else None,
        "suggestions": list(suggestions),
    }
    if lazy is not None:
        context["lazy"] = lazy
    return context
