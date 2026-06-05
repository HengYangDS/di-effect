"""Tests for governance transition runtime plan lowering."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import NoReturn

from di_effect_contracts.repo.governance.kernel.errors import build_governance_error
from di_effect_contracts.repo.governance.kernel.intents import build_governance_intent
from di_effect_contracts.repo.governance.kernel.plans import build_governance_plan
from di_effect_contracts.repo.governance.kernel.subjects import build_governance_subject
from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_core.result.base import Result
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.effects import GovernanceEffectEnv
from di_effect_governance.kernel.runtime import GovernanceTransitionRuntime
from di_effect_governance.kernel.runtime_plans import build_governance_pack_manifest
from di_effect_governance.kernel.runtime_plans import build_governance_runtime_plan

# ============================================================================
# Private Helpers
# ============================================================================


class _StateScanner:
    def scan_state(self, plan: object) -> Mapping[str, object]:
        return {'refs': ['scan://repo.kernel/changed-state']}


class _AdviceProducer:
    def produce_advice(self, plan: object, evidence_bundle: object) -> Mapping[str, object]:
        return {'refs': ['advice://repo.kernel/recommendation']}


class _ProofRunner:
    def run_proofs(self, plan: object, evidence_bundle: object) -> object:
        return Result.success(['proof://repo.kernel/layout'])


class _EvidencePublisher:
    def publish_evidence(self, evidence_bundle: object) -> str:
        return 'evidence://repo.kernel/bundle'


class _ChroniclePublisher:
    def publish_chronicle(self, chronicle_event: object) -> tuple[str, ...]:
        return ('chronicle://repo.kernel/event',)


class _ProjectionPublisher:
    def publish_projection(self, outcome: object) -> Mapping[str, str]:
        return {'ref': 'projection://repo.kernel/view'}


class _ExplodingProofRunner:
    def run_proofs(self, plan: object, evidence_bundle: object) -> object:
        raise RuntimeError('proof runner unavailable')


class _FailingEvidencePublisher:
    def publish_evidence(self, evidence_bundle: object) -> object:
        return Result.failure(
            build_governance_error(
                'adapter.evidence_denied',
                'evidence sink rejected the bundle',
                stage='evidence',
            )
        )


class _BrokenClock:
    def timestamp(self) -> float:
        return 0.0

    def monotonic(self) -> float:
        return 0.0

    def utc_now(self) -> NoReturn:
        raise RuntimeError('clock unavailable')


def _repo_kernel_subject() -> object:
    return build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )


def _repo_kernel_intent() -> object:
    return build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_governance_runtime_plan_preserves_transition_contract_and_proofs() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        requested_verbs=['resolve', 'verify'],
        reuse_decision='extend',
    )
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )
    governance_plan = build_governance_plan(
        intent,
        [subject],
        proof_set_ids=['docs-check'],
        metadata={'source': 'unit'},
    )

    runtime_plan = build_governance_runtime_plan(
        governance_plan,
        mode='advise',
        profile_id='repo.local',
        metadata={'operator': 'codex'},
    )

    assert runtime_plan.plan_id == 'plan.transition.commit.repo.kernel.advise'
    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'repo.local'
    assert runtime_plan.pack_id == 'governance'
    assert runtime_plan.proof_set_ids == ('docs-check', 'kernel-governance')
    assert runtime_plan.transition_contract.to_dict()['reuse_decision'] == 'extend'
    assert runtime_plan.metadata.to_dict() == {
        'governance_intent_id': 'governance.intent.commit.repo.kernel',
        'governance_stage': 'commit',
        'operator': 'codex',
        'source': 'unit',
    }


def test_build_governance_runtime_plan_applies_profile_and_pack_manifest() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    subject = build_governance_subject(
        subject_id='repo.kernel',
        owner_surface='system/tao.md',
        proof_set_ids=['kernel-governance'],
    )
    governance_plan = build_governance_plan(intent, [subject])
    profile = build_transition_profile(
        profile_id='repo.local',
        rail='governance',
        mode='advise',
        proof_set_ids=['profile-proof'],
    )
    pack = build_governance_pack_manifest(proof_set_ids=['pack-proof'])

    runtime_plan = build_governance_runtime_plan(
        governance_plan,
        profile=profile,
        pack_manifest=pack,
    )

    assert runtime_plan.mode == 'advise'
    assert runtime_plan.profile_id == 'repo.local'
    assert runtime_plan.pack_id == 'governance'
    assert runtime_plan.proof_set_ids == (
        'kernel-governance',
        'profile-proof',
        'pack-proof',
    )
    assert runtime_plan.metadata.to_dict()['pack.rail'] == 'governance'


def test_governance_transition_runtime_builds_observe_advise_outcome() -> None:
    subject = _repo_kernel_subject()
    intent = _repo_kernel_intent()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        replay_commands=['./di-effect repo check layout module-layout --changed-only'],
    )

    result = runtime.run_intent(intent, mode='advise')

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.run.plan.mode == 'advise'
    assert outcome.run.plan.pack_id == 'governance'
    assert outcome.evidence_bundle.proof_set_ids == ('kernel-governance',)
    assert outcome.evidence_bundle.replay_commands == (
        './di-effect repo check layout module-layout --changed-only',
    )
    assert outcome.evidence_bundle.evidence_refs == ()
    assert outcome.run.metadata.to_dict()['proof.executed'] is False
    assert outcome.chronicle_event.to_dict()['event'] == 'governance.transition.advised'
    assert outcome.notes == 'planning runtime completed without mutation or proof execution'


def test_governance_transition_runtime_uses_injected_clock_for_runtime_records() -> None:
    subject = _repo_kernel_subject()
    intent = _repo_kernel_intent()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(
            subject_resolver=lambda _intent: [subject],
            clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=5.0),
        ),
    )

    result = runtime.run_intent(intent, mode='observe')

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.run.started_at == '2023-11-14T22:13:20.500000+00:00'
    assert outcome.run.finished_at == '2023-11-14T22:13:20.500000+00:00'
    assert outcome.run.metadata.to_dict()['runtime.recorded_at_utc'] == (
        '2023-11-14T22:13:20.500000+00:00'
    )
    assert outcome.evidence_bundle.metadata.to_dict()['runtime.recorded_at_utc'] == (
        '2023-11-14T22:13:20.500000+00:00'
    )
    assert outcome.chronicle_event.to_dict()['recorded_at_utc'] == (
        '2023-11-14T22:13:20.500000+00:00'
    )


def test_governance_transition_runtime_returns_result_failure_when_clock_fails() -> None:
    subject = _repo_kernel_subject()
    intent = _repo_kernel_intent()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(
            subject_resolver=lambda _intent: [subject],
            clock=_BrokenClock(),
        ),
    )

    result = runtime.run_intent(intent, mode='observe')
    error = result.fold(lambda failure: failure, lambda _outcome: None)

    assert result.is_failure()
    assert error is not None
    assert error.code == 'governance.runtime_clock_failed'
    assert error.stage == 'run'
    assert error.details.to_dict()['capability'] == 'clock.utc_now'


def test_governance_transition_runtime_invokes_optional_runtime_adapters() -> None:
    subject = _repo_kernel_subject()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        runtime_adapters=GovernanceRuntimeAdapters(
            state_scanner=_StateScanner(),
            advice_producer=_AdviceProducer(),
            proof_runner=_ProofRunner(),
            evidence_publisher=_EvidencePublisher(),
            chronicle_publisher=_ChroniclePublisher(),
            projection_publisher=_ProjectionPublisher(),
        ),
    )

    result = runtime.run_intent(_repo_kernel_intent(), mode='observe')

    assert result.is_success()
    outcome = result.unwrap()
    assert outcome.evidence_bundle.evidence_refs == (
        'scan://repo.kernel/changed-state',
        'advice://repo.kernel/recommendation',
        'proof://repo.kernel/layout',
        'evidence://repo.kernel/bundle',
        'chronicle://repo.kernel/event',
        'projection://repo.kernel/view',
    )
    assert outcome.run.backend_refs == (
        'governance.runtime.planning',
        'mode.observe',
        'governance.adapter.scanner',
        'governance.adapter.advice',
        'governance.adapter.proof',
        'governance.adapter.evidence',
        'governance.adapter.chronicle',
        'governance.adapter.projection',
    )
    assert outcome.run.metadata.to_dict()['scanner.executed'] is True
    assert outcome.run.metadata.to_dict()['advice.executed'] is True
    assert outcome.run.metadata.to_dict()['proof.executed'] is True
    assert outcome.metadata.to_dict()['advice.refs'] == ('advice://repo.kernel/recommendation',)
    assert outcome.metadata.to_dict()['projection.refs'] == ('projection://repo.kernel/view',)


def test_governance_transition_runtime_missing_adapter_method_returns_governance_error() -> None:
    subject = _repo_kernel_subject()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        runtime_adapters=GovernanceRuntimeAdapters(advice_producer=object()),
    )

    result = runtime.run_intent(_repo_kernel_intent(), mode='observe')

    assert result.is_failure()
    assert result.error.code == 'governance.runtime_adapter_failure'
    assert result.error.stage == 'advise'
    assert tuple(result.error.details.to_dict()['methods']) == ('produce_advice', 'advise')


def test_governance_transition_runtime_adapter_exception_returns_governance_error() -> None:
    subject = _repo_kernel_subject()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        runtime_adapters=GovernanceRuntimeAdapters(proof_runner=_ExplodingProofRunner()),
    )

    result = runtime.run_intent(_repo_kernel_intent(), mode='observe')

    assert result.is_failure()
    assert result.error.code == 'governance.runtime_adapter_exception'
    assert result.error.stage == 'prove'
    assert result.error.details.to_dict()['exception_type'] == 'RuntimeError'


def test_governance_transition_runtime_adapter_failure_returns_governance_error() -> None:
    subject = _repo_kernel_subject()
    runtime = GovernanceTransitionRuntime(
        GovernanceEffectEnv(subject_resolver=lambda _intent: [subject]),
        runtime_adapters=GovernanceRuntimeAdapters(
            evidence_publisher=_FailingEvidencePublisher(),
        ),
    )

    result = runtime.run_intent(_repo_kernel_intent(), mode='observe')

    assert result.is_failure()
    assert result.error.code == 'adapter.evidence_denied'
    assert result.error.stage == 'evidence'


def test_governance_transition_runtime_rejects_mutation_modes_for_now() -> None:
    intent = build_governance_intent(
        stage='commit',
        subject_ids=['repo.kernel'],
        reuse_decision='extend',
    )
    runtime = GovernanceTransitionRuntime(GovernanceEffectEnv(subject_resolver=lambda _intent: []))

    result = runtime.run_intent(intent, mode='block')

    assert result.is_failure()
    assert result.error.code == 'governance.runtime_mode_unsupported'
