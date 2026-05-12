"""DI+Effect governance planning kernel.

Responsibility: compose governed transition planning as ``Effect`` values over injected runtime
capabilities.
Usage: import from CLI, MCP, CI, or agent surfaces that need to plan governed repo transitions
without owning governance semantics locally.
Boundary: planning composition only; adapters own scanning, mutation, proof execution, persistence,
and projection publishing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.governance.kernel.errors import GovernanceError
from di_effect_contracts.repo.governance.kernel.errors import build_governance_error
from di_effect_contracts.repo.governance.kernel.intents import GovernanceIntent
from di_effect_contracts.repo.governance.kernel.plans import GovernancePlan
from di_effect_contracts.repo.governance.kernel.plans import build_governance_plan
from di_effect_contracts.repo.governance.kernel.subjects import GovernanceSubject
from di_effect_contracts.repo.governance.kernel.subjects import normalize_governance_subjects
from di_effect_contracts.repo.transitions.contract.fields import TRANSITION_REUSE_DECISIONS
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_tokens,
)
from di_effect_core.result.base import Result
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Types and Constants
# ============================================================================

_SERVICE_MISSING_CODE = 'governance.missing_runtime_capability'
_SERVICE_EXCEPTION_CODE = 'governance.runtime_capability_exception'
_SUBJECT_UNRESOLVED_CODE = 'governance.subject_unresolved'
_REUSE_UNDECLARED_CODE = 'governance.reuse_decision_missing'
_REUSE_UNSUPPORTED_CODE = 'governance.reuse_decision_unsupported'
_PLAN_INVALID_CODE = 'governance.plan_invalid'

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceEffectEnv:
    """Runtime capabilities injected into governance ``Effect`` programs."""

    subject_resolver: object
    reuse_decider: Optional[object] = None
    proof_selector: Optional[object] = None
    plan_validator: Optional[object] = None


def resolve_subjects(
    intent: GovernanceIntent,
) -> Effect[GovernanceEffectEnv, GovernanceError, Tuple[GovernanceSubject, ...]]:
    """Return an effect that resolves governed subjects through the injected resolver."""

    def _run(env: GovernanceEffectEnv) -> Result[GovernanceError, Tuple[GovernanceSubject, ...]]:
        return _invoke_runtime_capability(
            env.subject_resolver,
            ('resolve_subjects', 'resolve'),
            intent,
            stage='resolve',
        ).flat_map(lambda value: _subjects_result(value, intent))

    return Effect(_run)


def decide_reuse(
    intent: GovernanceIntent,
    subjects: Iterable[GovernanceSubject],
) -> Effect[GovernanceEffectEnv, GovernanceError, str]:
    """Return an effect that resolves the transition reuse decision."""
    if intent.reuse_decision:
        return Effect.pure(intent.reuse_decision)

    subject_rows = tuple(subjects)

    def _run(env: GovernanceEffectEnv) -> Result[GovernanceError, str]:
        if env.reuse_decider is None:
            return Result.failure(
                build_governance_error(
                    _REUSE_UNDECLARED_CODE,
                    'reuse_decision is required when no reuse_decider is injected',
                    stage='decide',
                    subject_ids=[subject.subject_id for subject in subject_rows],
                )
            )
        return _invoke_runtime_capability(
            env.reuse_decider,
            ('decide_reuse', 'decide'),
            intent,
            subject_rows,
            stage='decide',
        ).flat_map(lambda value: _reuse_decision_result(value, subject_rows))

    return Effect(_run)


def select_proofs(
    intent: GovernanceIntent,
    subjects: Iterable[GovernanceSubject],
    reuse_decision: str,
) -> Effect[GovernanceEffectEnv, GovernanceError, Tuple[str, ...]]:
    """Return an effect that selects proof ids for a governed transition plan."""
    subject_rows = tuple(subjects)

    def _run(env: GovernanceEffectEnv) -> Result[GovernanceError, Tuple[str, ...]]:
        if env.proof_selector is None:
            return Result.success(_subject_proof_ids(subject_rows))
        return _invoke_runtime_capability(
            env.proof_selector,
            ('select_proofs', 'select'),
            intent,
            subject_rows,
            reuse_decision,
            stage='prove',
        ).map(lambda value: tuple(normalize_transition_contract_tokens(value)))

    return Effect(_run)


def build_transition_plan(
    intent: GovernanceIntent,
    subjects: Iterable[GovernanceSubject],
    reuse_decision: str,
    proof_set_ids: Iterable[str],
) -> Effect[GovernanceEffectEnv, GovernanceError, GovernancePlan]:
    """Return an effect that builds a normalized transition plan from pure contracts."""
    subject_rows = tuple(subjects)
    proof_ids = tuple(proof_set_ids)

    def _run(_env: GovernanceEffectEnv) -> Result[GovernanceError, GovernancePlan]:
        try:
            return Result.success(
                build_governance_plan(
                    intent,
                    subject_rows,
                    reuse_decision=reuse_decision,
                    proof_set_ids=proof_ids,
                )
            )
        except Exception as exc:  # noqa: BLE001
            return Result.failure(
                build_governance_error(
                    _PLAN_INVALID_CODE,
                    str(exc),
                    stage='plan',
                    subject_ids=[subject.subject_id for subject in subject_rows],
                    details={'exception_type': type(exc).__name__},
                )
            )

    return Effect(_run)


def validate_plan(
    plan: GovernancePlan,
) -> Effect[GovernanceEffectEnv, GovernanceError, GovernancePlan]:
    """Return an effect that validates a plan through the injected validator, when present."""

    def _run(env: GovernanceEffectEnv) -> Result[GovernanceError, GovernancePlan]:
        if env.plan_validator is None:
            return Result.success(plan)
        return _invoke_runtime_capability(
            env.plan_validator,
            ('validate_plan', 'validate'),
            plan,
            stage='verify',
        ).flat_map(lambda value: _validated_plan_result(value, plan))

    return Effect(_run)


def plan_governance_transition(
    intent: GovernanceIntent,
) -> Effect[GovernanceEffectEnv, GovernanceError, GovernancePlan]:
    """Compose subject resolution, reuse decision, proof selection, planning, and validation."""
    return resolve_subjects(intent).flat_map(
        lambda subjects: decide_reuse(intent, subjects).flat_map(
            lambda reuse: select_proofs(intent, subjects, reuse).flat_map(
                lambda proof_ids: build_transition_plan(
                    intent,
                    subjects,
                    reuse,
                    proof_ids,
                ).flat_map(validate_plan)
            )
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _invoke_runtime_capability(
    capability: object,
    method_names: Tuple[str, ...],
    *args: object,
    stage: str,
) -> Result[GovernanceError, object]:
    method = _resolve_runtime_method(capability, method_names)
    if method is None:
        return Result.failure(
            build_governance_error(
                _SERVICE_MISSING_CODE,
                'missing governance runtime capability method',
                stage=stage,
                details={'methods': method_names},
            )
        )
    try:
        value = method(*args)
    except Exception as exc:  # noqa: BLE001
        return Result.failure(
            build_governance_error(
                _SERVICE_EXCEPTION_CODE,
                str(exc),
                stage=stage,
                details={'exception_type': type(exc).__name__},
            )
        )
    if is_result_instance(value):
        result_value = cast('Result[object, object]', value)
        return result_value.map_error(lambda error: _coerce_governance_error(error, stage=stage))
    return Result.success(value)


def _resolve_runtime_method(
    capability: object,
    method_names: Tuple[str, ...],
) -> Optional[Callable[..., object]]:
    if capability is None:
        return None
    for method_name in method_names:
        method = getattr(capability, method_name, None)
        if callable(method):
            return method
    if callable(capability):
        return capability
    return None


def _subjects_result(
    value: object,
    intent: GovernanceIntent,
) -> Result[GovernanceError, Tuple[GovernanceSubject, ...]]:
    try:
        subjects = normalize_governance_subjects(value)
    except Exception as exc:  # noqa: BLE001
        return Result.failure(
            build_governance_error(
                _SUBJECT_UNRESOLVED_CODE,
                str(exc),
                stage='resolve',
                subject_ids=intent.subject_ids,
                details={'exception_type': type(exc).__name__},
            )
        )
    if not subjects:
        return Result.failure(
            build_governance_error(
                _SUBJECT_UNRESOLVED_CODE,
                'subject resolution returned no subjects',
                stage='resolve',
                subject_ids=intent.subject_ids,
            )
        )
    return Result.success(subjects)


def _reuse_decision_result(
    value: object,
    subjects: Iterable[GovernanceSubject],
) -> Result[GovernanceError, str]:
    token = str(value or '').strip().lower()
    if token not in TRANSITION_REUSE_DECISIONS:
        return Result.failure(
            build_governance_error(
                _REUSE_UNSUPPORTED_CODE,
                f'unsupported reuse_decision: {token or "<empty>"}',
                stage='decide',
                subject_ids=[subject.subject_id for subject in subjects],
            )
        )
    return Result.success(token)


def _validated_plan_result(
    value: object,
    plan: GovernancePlan,
) -> Result[GovernanceError, GovernancePlan]:
    if value in (None, True):
        return Result.success(plan)
    if isinstance(value, GovernancePlan):
        return Result.success(value)
    if value is False:
        return Result.failure(
            build_governance_error(
                _PLAN_INVALID_CODE,
                'plan validator rejected the governance plan',
                stage='verify',
                subject_ids=plan.transition_contract.get('subject_ids', []),
            )
        )
    return Result.success(plan)


def _subject_proof_ids(subjects: Iterable[GovernanceSubject]) -> Tuple[str, ...]:
    rows = []
    seen = set()
    for subject in subjects:
        for proof_id in subject.proof_set_ids:
            if proof_id in seen:
                continue
            seen.add(proof_id)
            rows.append(proof_id)
    return tuple(rows)


def _coerce_governance_error(error: object, *, stage: str) -> GovernanceError:
    if isinstance(error, GovernanceError):
        return error
    if isinstance(error, Exception):
        return build_governance_error(
            _SERVICE_EXCEPTION_CODE,
            str(error),
            stage=stage,
            details={'exception_type': type(error).__name__},
        )
    return build_governance_error(
        'governance.runtime_capability_failure',
        str(error or 'governance runtime capability failed'),
        stage=stage,
    )
