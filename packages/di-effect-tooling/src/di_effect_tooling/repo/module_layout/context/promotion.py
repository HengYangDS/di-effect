"""Module-layout context promotion helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.repo.module_layout.policy_parsing import context_spec

# ============================================================================
# Public API
# ============================================================================


def promote_context_for_main_guard(policy: dict, context: str) -> Optional[str]:
    """Return the promoted context when a main guard is present."""
    spec = context_spec(policy, context)
    if spec is None:
        return None
    value = spec.get('promote_to_context_on_main_guard')
    if not isinstance(value, str):
        return None
    token = value.strip()
    return token or None


def promote_context_for_typer_surface(policy: dict, context: str) -> Optional[str]:
    """Return the promoted context when a Typer command surface is present."""
    spec = context_spec(policy, context)
    if spec is None:
        return None
    value = spec.get('promote_to_context_on_typer_surface')
    if not isinstance(value, str):
        return None
    token = value.strip()
    return token or None


def promote_context_for_command_surface(policy: dict, context: str) -> Optional[str]:
    """Return the promoted context when a package-owned command surface is present."""
    spec = context_spec(policy, context)
    if spec is None:
        return None
    value = spec.get('promote_to_context_on_command_surface')
    if not isinstance(value, str):
        return None
    token = value.strip()
    return token or None
