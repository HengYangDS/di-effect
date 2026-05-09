"""Policy step Result scalar and row projection.

Responsibility: expose read-only accessors and JSON row projection for canonical step Results.
Usage: import from timing, execution control, and event emission owners.
Boundary: projection only; construction and event emission live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepFailure
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepSuccess
from di_effect_tooling.repo.policy.runtime.execution.result.payload import policy_step_payload

# ============================================================================
# Public API
# ============================================================================


def policy_step_result_failed(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
) -> bool:
    """Return whether one step Result is a failure."""
    return isinstance(result, Failure)


def policy_step_result_label(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
) -> str:
    """Return the label carried by one step Result."""
    return policy_step_payload(result).label


def policy_step_result_seconds(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
) -> float:
    """Return the measured seconds carried by one step Result."""
    return float(policy_step_payload(result).seconds)


def policy_step_result_exit_code(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
) -> int:
    """Return the exit code carried by one step Result."""
    return int(policy_step_payload(result).exit_code)


def policy_step_result_row(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
) -> dict:
    """Project one canonical JSON-serializable row from a step Result."""
    payload = policy_step_payload(result)
    return {
        'label': payload.label,
        'step_id': payload.step_id,
        'seconds': float(payload.seconds),
        'exit_code': int(payload.exit_code),
        'outcome': str(payload.outcome),
        'cached': bool(payload.cached),
        'reprobe_state': str(payload.reprobe_state),
    }
