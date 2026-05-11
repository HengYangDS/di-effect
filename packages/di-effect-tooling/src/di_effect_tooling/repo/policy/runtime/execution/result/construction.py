"""Policy step Result construction.

Responsibility: build and update canonical policy step execution Results from step metadata.
Usage: import from execution control and reprobe runtime.
Boundary: construction only; row projection and event emission live in siblings.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_core.result.base import Result
from di_effect_tooling.repo.policy.model.step_identity.resolution import resolve_policy_step_id
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepFailure
from di_effect_tooling.repo.policy.runtime.execution.result.model import PolicyStepSuccess
from di_effect_tooling.repo.policy.runtime.execution.result.payload import policy_step_payload
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_preflight_policy,
)
from di_effect_tooling.repo.policy.runtime.step_policy.registry import (
    resolve_policy_runtime_result_contract,
)

# ============================================================================
# Public API
# ============================================================================


def build_policy_step_result(
    step: Mapping[str, object],
    *,
    seconds: float,
    exit_code: int,
    outcome: Optional[str] = None,
    cached: bool = False,
    reprobe_state: str = 'not_requested',
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    """Build the canonical Result payload for one repo-policy step execution."""
    contract = resolve_policy_runtime_result_contract(step)
    label = _resolve_step_label(step)
    step_id = resolve_policy_step_id(step, fallback_label=label)
    resolved_outcome = str(
        outcome or (contract.success_outcome if int(exit_code) == 0 else contract.failure_outcome)
    ).strip()
    if int(exit_code) == 0:
        return Result.success(
            PolicyStepSuccess(
                step_id=step_id,
                label=label,
                seconds=float(seconds),
                exit_code=0,
                outcome=resolved_outcome or contract.success_outcome,
                cached=bool(cached),
                reprobe_state=str(reprobe_state or 'not_requested'),
            )
        )
    return Result.failure(
        PolicyStepFailure(
            step_id=step_id,
            label=label,
            seconds=float(seconds),
            exit_code=int(exit_code),
            outcome=resolved_outcome or contract.failure_outcome,
            cached=bool(cached),
            reprobe_state=str(reprobe_state or 'not_requested'),
        )
    )


def build_policy_step_preflight_cache_hit_result(
    step: Mapping[str, object],
    *,
    seconds: float,
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    """Build the canonical Result for one preflight cache-hit policy step."""
    preflight_policy = resolve_policy_runtime_preflight_policy(step)
    outcome = 'preflight_cache_hit'
    if preflight_policy is not None:
        token = str(preflight_policy.success_outcome or '').strip()
        if token:
            outcome = token
    return build_policy_step_result(
        step,
        seconds=seconds,
        exit_code=0,
        outcome=outcome,
        cached=True,
    )


def build_policy_step_reprobe_resolved_result(
    step: Mapping[str, object],
    *,
    seconds: float,
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    """Build the canonical Result for one reprobe-resolved policy step."""
    contract = resolve_policy_runtime_result_contract(step)
    return build_policy_step_result(
        step,
        seconds=seconds,
        exit_code=0,
        outcome=contract.reprobe_resolved_outcome,
        reprobe_state='resolved',
    )


def update_policy_step_result(
    result: Result[PolicyStepFailure, PolicyStepSuccess],
    *,
    seconds: Optional[float] = None,
    exit_code: Optional[int] = None,
    outcome: Optional[str] = None,
    cached: Optional[bool] = None,
    reprobe_state: Optional[str] = None,
) -> Result[PolicyStepFailure, PolicyStepSuccess]:
    """Return one updated step Result while preserving the stable step identity."""
    payload = policy_step_payload(result)
    return build_policy_step_result(
        {
            'label': payload.label,
            'step_id': payload.step_id,
        },
        seconds=payload.seconds if seconds is None else float(seconds),
        exit_code=payload.exit_code if exit_code is None else int(exit_code),
        outcome=payload.outcome if outcome is None else str(outcome),
        cached=payload.cached if cached is None else bool(cached),
        reprobe_state=(payload.reprobe_state if reprobe_state is None else str(reprobe_state)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_step_label(step: Mapping[str, object]) -> str:
    return str(step.get('label', 'policy-step') or 'policy-step')
