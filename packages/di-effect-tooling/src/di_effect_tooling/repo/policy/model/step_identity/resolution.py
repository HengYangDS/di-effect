"""Policy step identity resolution helpers.

Responsibility: resolve the stable policy step identity for one step mapping.
Usage: import from policy runtime/listing code that must tolerate partially declared steps.
Boundary: resolution only; identity constants live in semantic sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


def resolve_policy_step_id(
    step: Optional[Mapping[str, object]],
    *,
    fallback_label: Optional[str] = None,
) -> str:
    """Return the stable policy step identity for one step mapping."""
    if isinstance(step, Mapping):
        raw_step_id = str(step.get('step_id', '') or '').strip()
        if raw_step_id:
            return raw_step_id
        if fallback_label is None:
            fallback_label = str(step.get('label', '') or '').strip()
    label = str(fallback_label or '').strip()
    return label or 'policy-step'
