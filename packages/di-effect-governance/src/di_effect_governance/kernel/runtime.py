"""Governance transition runtime composition.

Responsibility: compose governance planning with transition runtime records and optional
observe/advise adapter invocation.
Usage: import from CLI, MCP, CI, or agent surfaces that need a provider-neutral governance runtime
boundary.
Boundary: observe/advise runtime envelope only; no built-in mutation, scanner, proof runner,
Chronicle writer, projection publisher, or rollback behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.governance.kernel.errors import GovernanceError
from di_effect_contracts.repo.governance.kernel.errors import build_governance_error
from di_effect_contracts.repo.governance.kernel.intents import GovernanceIntent
from di_effect_contracts.repo.governance.kernel.plans import GovernancePlan
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionPackManifest
from di_effect_contracts.repo.transitions.runtime.context.profiles import TransitionProfile
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_mode,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.normalization import transition_contract_id
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run
from di_effect_core.result.base import Result

from .adapters.runtime import GovernanceRuntimeAdapterResult
from .adapters.runtime import GovernanceRuntimeAdapters
from .adapters.runtime import apply_governance_runtime_adapter_result
from .adapters.runtime import run_governance_runtime_adapters
from .effects import GovernanceEffectEnv
from .effects import plan_governance_transition
from .runtime_plans import build_governance_pack_manifest
from .runtime_plans import build_governance_runtime_plan

# ============================================================================
# Types and Constants
# ============================================================================

_OBSERVE_ADVISE_MODES = ('observe', 'advise')
_UNSUPPORTED_MODE_CODE = 'governance.runtime_mode_unsupported'
_RUNTIME_CLOCK_FAILED_CODE = 'governance.runtime_clock_failed'

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceTransitionRuntime:
    """Observe/advise runtime envelope for governed transition planning and optional adapters."""

    env: GovernanceEffectEnv
    profile: TransitionProfile | None = None
    pack_manifest: TransitionPackManifest | None = None
    runtime_adapters: GovernanceRuntimeAdapters | None = None
    replay_commands: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )

    def run_intent(
        self,
        intent: GovernanceIntent,
        *,
        mode: str = 'observe',
        profile: TransitionProfile | None = None,
        pack_manifest: TransitionPackManifest | None = None,
        runtime_adapters: GovernanceRuntimeAdapters | None = None,
        replay_commands: object = None,
        metadata: Mapping[str, object] | None = None,
    ) -> Result[GovernanceError, TransitionOutcome]:
        """Plan and wrap one governance intent as a transition runtime outcome."""
        selected_mode = normalize_transition_runtime_mode(mode)
        if selected_mode not in _OBSERVE_ADVISE_MODES:
            return Result.failure(
                build_governance_error(
                    _UNSUPPORTED_MODE_CODE,
                    'governance runtime currently supports observe and advise modes only',
                    stage='run',
                    subject_ids=intent.subject_ids,
                    details={'mode': selected_mode},
                )
            )
        selected_profile = profile or self.profile
        selected_pack = pack_manifest or self.pack_manifest or build_governance_pack_manifest()
        selected_adapters = runtime_adapters or self.runtime_adapters
        selected_replay_commands = _merge_runtime_tokens(self.replay_commands, replay_commands)
        return (
            plan_governance_transition(intent)
            .run(self.env)
            .flat_map(
                lambda plan: _runtime_recorded_at_result(self.env, intent).flat_map(
                    lambda recorded_at_utc: _runtime_outcome_result(
                        plan,
                        mode=selected_mode,
                        profile=selected_profile,
                        pack_manifest=selected_pack,
                        replay_commands=selected_replay_commands,
                        metadata=metadata,
                        recorded_at_utc=recorded_at_utc,
                    )
                )
            )
            .flat_map(
                lambda outcome: _runtime_adapters_outcome_result(
                    outcome,
                    adapters=selected_adapters,
                )
            )
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_recorded_at_result(
    env: GovernanceEffectEnv,
    intent: GovernanceIntent,
) -> Result[GovernanceError, str]:
    try:
        return Result.success(env.clock.utc_now().isoformat())
    except Exception as exc:  # noqa: BLE001
        return Result.failure(
            build_governance_error(
                _RUNTIME_CLOCK_FAILED_CODE,
                str(exc),
                stage='run',
                subject_ids=intent.subject_ids,
                details={
                    'capability': 'clock.utc_now',
                    'exception_type': type(exc).__name__,
                },
            )
        )


def _runtime_outcome_result(
    plan: GovernancePlan,
    *,
    mode: str,
    profile: TransitionProfile | None,
    pack_manifest: TransitionPackManifest,
    replay_commands: tuple[str, ...],
    metadata: Mapping[str, object] | None,
    recorded_at_utc: str,
) -> Result[GovernanceError, TransitionOutcome]:
    try:
        return Result.success(
            _build_runtime_outcome(
                plan,
                mode=mode,
                profile=profile,
                pack_manifest=pack_manifest,
                replay_commands=replay_commands,
                metadata=metadata,
                recorded_at_utc=recorded_at_utc,
            )
        )
    except Exception as exc:  # noqa: BLE001
        return Result.failure(
            build_governance_error(
                'governance.runtime_outcome_invalid',
                str(exc),
                stage='run',
                subject_ids=plan.transition_contract.get('subject_ids', []),
                details={'exception_type': type(exc).__name__},
            )
        )


def _runtime_adapters_outcome_result(
    outcome: TransitionOutcome,
    *,
    adapters: GovernanceRuntimeAdapters | None,
) -> Result[GovernanceError, TransitionOutcome]:
    if adapters is None:
        return Result.success(outcome)
    return run_governance_runtime_adapters(outcome, adapters).flat_map(
        lambda adapter_result: _apply_runtime_adapter_result(
            outcome,
            adapter_result=adapter_result,
        )
    )


def _apply_runtime_adapter_result(
    outcome: TransitionOutcome,
    *,
    adapter_result: GovernanceRuntimeAdapterResult,
) -> Result[GovernanceError, TransitionOutcome]:
    try:
        return Result.success(
            apply_governance_runtime_adapter_result(
                outcome,
                adapter_result,
            )
        )
    except Exception as exc:  # noqa: BLE001
        return Result.failure(
            build_governance_error(
                'governance.runtime_adapter_result_invalid',
                str(exc),
                stage='run',
                subject_ids=outcome.run.plan.transition_contract.to_dict().get('subject_ids', []),
                details={'exception_type': type(exc).__name__},
            )
        )


def _build_runtime_outcome(
    plan: GovernancePlan,
    *,
    mode: str,
    profile: TransitionProfile | None,
    pack_manifest: TransitionPackManifest,
    replay_commands: tuple[str, ...],
    metadata: Mapping[str, object] | None,
    recorded_at_utc: str,
) -> TransitionOutcome:
    runtime_plan = build_governance_runtime_plan(
        plan,
        mode=mode,
        profile=profile,
        pack_manifest=pack_manifest,
        metadata=metadata,
    )
    transition_id = transition_contract_id(runtime_plan.transition_contract.to_dict())
    evidence = build_evidence_bundle(
        transition_id=transition_id,
        proof_set_ids=runtime_plan.proof_set_ids,
        artifact_refs=[artifact.artifact_id for artifact in runtime_plan.artifacts],
        replay_commands=replay_commands,
        summary=f'governance transition planned in {mode} mode',
        metadata={
            'runtime.scope': 'planning',
            'runtime.recorded_at_utc': recorded_at_utc,
            'governance.intent_id': plan.intent.intent_id,
        },
    )
    run = build_transition_run(
        plan=runtime_plan,
        status='succeeded',
        backend_refs=['governance.runtime.planning', f'mode.{mode}'],
        evidence_bundle=evidence,
        started_at=recorded_at_utc,
        finished_at=recorded_at_utc,
        metadata={
            'runtime.scope': 'planning',
            'runtime.recorded_at_utc': recorded_at_utc,
            'mutation.executed': False,
            'proof.executed': False,
        },
    )
    return build_transition_outcome(
        run=run,
        status='succeeded',
        evidence_bundle=evidence,
        chronicle_event=_chronicle_event(
            transition_id=transition_id,
            plan_id=runtime_plan.plan_id,
            mode=mode,
            recorded_at_utc=recorded_at_utc,
        ),
        notes='planning runtime completed without mutation or proof execution',
        metadata={
            'runtime.scope': 'planning',
            'runtime.recorded_at_utc': recorded_at_utc,
            'governance.intent_id': plan.intent.intent_id,
        },
    )


def _chronicle_event(
    *,
    transition_id: str,
    plan_id: str,
    mode: str,
    recorded_at_utc: str,
) -> Mapping[str, object]:
    event_suffix = 'advised' if mode == 'advise' else 'observed'
    return {
        'event': f'governance.transition.{event_suffix}',
        'transition_id': transition_id,
        'plan_id': plan_id,
        'mode': mode,
        'runtime_scope': 'planning',
        'recorded_at_utc': recorded_at_utc,
    }


def _merge_runtime_tokens(*rows: object) -> tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in normalize_transition_runtime_tokens(row):
            normalized = normalize_transition_runtime_text(token)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            values.append(normalized)
    return tuple(values)
