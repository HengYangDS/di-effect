"""Hook settings shell hints.

Responsibility: render operator-facing DI_EFFECT_HOOKS assignment hints.
Usage: imported by hook runtime coordination and error guidance.
Boundary: hint rendering only; semantic settings accessors live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.hooks.settings.model import HOOKS_ENV
from di_effect_tooling.repo.hooks.settings.parsing import normalize_key

# ============================================================================
# Public API
# ============================================================================


def hook_hint(key: str, value: object) -> str:
    """Return one shell-friendly hook assignment hint."""
    return f"{HOOKS_ENV}='{normalize_key(key)}={value}'"
