"""Policy step Result hook-event emission.

Responsibility: emit the canonical hook event for each finished policy step Result.
Usage: import from policy execution control after step execution/reprobe resolution.
Boundary: event side effects only; Result construction and row projection live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events.constants import SEVERITY_ERROR
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.envelope import build_event
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.result.base import Result
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepFailure
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepSuccess
from di_effect_tooling.repo.policy.runtime.execution.result.projection import (
    policy_step_result_failed,
)
from di_effect_tooling.repo.policy.runtime.execution.result.projection import policy_step_result_row

# ============================================================================
# Types and Constants
# ============================================================================

_LANE_NAME = 'repo.policy.runtime'
_STEP_RESULT_EVENT = 'tooling.policy.step.evaluated'

# ============================================================================
# Public API
# ============================================================================


def emit_policy_step_result(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
    *,
    owner: str = 'execution',
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    """Emit one canonical hook event for the final repo-policy step Result."""
    hooks = get_global_hooks()
    if not hooks.has_listeners():
        return result
    payload = {
        **policy_step_result_row(result),
        'ok': not policy_step_result_failed(result),
    }
    with event_context(
        correlation_id=_correlation_id(owner, str(payload['step_id'])),
        scope_id=new_scope_id(),
    ):
        hooks.emit_event(
            build_event(
                _STEP_RESULT_EVENT,
                severity=SEVERITY_ERROR if policy_step_result_failed(result) else SEVERITY_INFO,
                payload=payload,
                context={
                    'lane': _LANE_NAME,
                    'owner': owner,
                },
                tags=('tooling', 'policy', owner),
            )
        )
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _correlation_id(owner: str, step_id: str) -> str:
    return f'policy.{owner}:{step_id}'
