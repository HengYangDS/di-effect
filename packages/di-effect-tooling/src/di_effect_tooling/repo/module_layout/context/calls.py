"""Module-layout top-level call context helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.module_layout.policy_parsing import context_spec
from di_effect_tooling.repo.module_layout.policy_parsing import string_tuple

# ============================================================================
# Public API
# ============================================================================


def context_allowed_top_level_calls(policy: dict, context: str) -> tuple[str, ...]:
    """Return context-wide top-level call exceptions."""
    spec = context_spec(policy, context)
    if spec is None:
        return ()
    return string_tuple(spec.get('allowed_top_level_calls'))
