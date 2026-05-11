"""Module-layout size-limit context helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.policy_parsing import as_level
from di_effect_tooling.repo.module_layout.policy_parsing import as_limit
from di_effect_tooling.repo.module_layout.policy_parsing import context_spec

# ============================================================================
# Public API
# ============================================================================


def context_size_limits(policy: dict, context: str) -> Tuple[int, int]:
    """Return soft and hard size thresholds for one context."""
    spec = context_spec(policy, context)
    if spec is None:
        return 0, 0
    size_limits = spec.get('size_limits')
    if not isinstance(size_limits, dict):
        return 0, 0
    return as_limit(size_limits.get('soft')), as_limit(size_limits.get('hard'))


def context_size_levels(policy: dict, context: str) -> Tuple[Optional[str], Optional[str]]:
    """Return enforcement levels for soft and hard size thresholds."""
    spec = context_spec(policy, context)
    if spec is None:
        return None, None
    size_limits = spec.get('size_limits')
    if not isinstance(size_limits, dict):
        return None, None
    return as_level(size_limits.get('soft_level')), as_level(size_limits.get('hard_level'))
