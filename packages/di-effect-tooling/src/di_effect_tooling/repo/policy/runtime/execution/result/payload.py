"""Policy step Result payload extraction.

Responsibility: unwrap the canonical success/failure payload from a Result.
Usage: import from result construction, projection, and event emission owners.
Boundary: extraction only; no row shaping or event side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import cast

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepFailure
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepPayload
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepSuccess

# ============================================================================
# Public API
# ============================================================================


def policy_step_payload(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
) -> PolicyStepPayload:
    """Return the success or failure payload carried by one step Result."""
    if isinstance(result, Failure):
        return cast('PolicyStepPayload', result.error)
    return cast('PolicyStepPayload', result.unwrap())
