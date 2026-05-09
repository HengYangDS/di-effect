"""Module-layout helper-section context policy."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.repo.module_layout.policy_parsing import context_spec

# ============================================================================
# Public API
# ============================================================================


def helper_section_for_context(policy: dict, context: str) -> Optional[str]:
    """Return the canonical helpers section name for one context."""
    spec = context_spec(policy, context)
    if spec is None:
        return None
    value = spec.get('helper_section')
    if not isinstance(value, str):
        return None
    token = value.strip()
    return token or None


def context_helpers_private_only(policy: dict, context: str) -> bool:
    """Return whether helpers in one context must remain private-only."""
    spec = context_spec(policy, context)
    return bool(spec and spec.get('helpers_private_only', False))
