"""Module-layout split-trigger context helpers."""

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


def context_split_trigger_limits(policy: dict, context: str) -> Tuple[int, int]:
    """Return split-trigger thresholds for one context."""
    spec = context_spec(policy, context)
    if spec is None:
        return 0, 0
    split_triggers = spec.get('split_triggers')
    if not isinstance(split_triggers, dict):
        return 0, 0
    return (
        as_limit(split_triggers.get('max_public_classes')),
        as_limit(split_triggers.get('max_public_functions')),
    )


def context_split_trigger_level(policy: dict, context: str) -> Optional[str]:
    """Return the enforcement level for split triggers."""
    spec = context_spec(policy, context)
    if spec is None:
        return None
    split_triggers = spec.get('split_triggers')
    if not isinstance(split_triggers, dict):
        return None
    return as_level(split_triggers.get('level'))
