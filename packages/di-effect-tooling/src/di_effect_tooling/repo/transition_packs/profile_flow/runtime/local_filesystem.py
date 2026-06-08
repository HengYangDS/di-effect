"""Local filesystem transition runtime.

Responsibility: execute the explicit local observe/advice/proof/evidence/chronicle/projection
closure for transition profiles.
Usage: import from the transition run flow when ``--filesystem-runtime`` is selected for ``advise``
or ``apply``.
Boundary: explicit local proof commands and local JSON evidence only; no provider execution,
provider persistence, rollback, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_contracts.repo.transitions.runtime.normalization import transition_contract_id
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run
from di_effect_governance.kernel.adapters.filesystem.chronicle import FilesystemChroniclePublisher
from di_effect_governance.kernel.adapters.filesystem.evidence import FilesystemEvidencePublisher
from di_effect_governance.kernel.adapters.filesystem.observe import FilesystemAdviceProducer
from di_effect_governance.kernel.adapters.filesystem.observe import FilesystemStateScanner
from di_effect_governance.kernel.adapters.filesystem.projection import FilesystemProjectionPublisher
from di_effect_governance.kernel.adapters.filesystem.proof import CommandProofRunner
from di_effect_governance.kernel.adapters.runtime import GovernanceRuntimeAdapters
from di_effect_governance.kernel.adapters.runtime import apply_governance_runtime_adapter_result
from di_effect_governance.kernel.adapters.runtime import run_governance_runtime_adapters

if TYPE_CHECKING:
    from di_effect_contracts.repo.governance.kernel.errors import GovernanceError

# ============================================================================
# Types and Constants
# ============================================================================

LOCAL_FILESYSTEM_RUNTIME_CLOSURE = 'local-filesystem'
DEFAULT_LOCAL_TRANSITION_EVIDENCE_SINK = 'var/evidence/transition-runs'

# ============================================================================
# Public API
# ============================================================================


def run_local_transition_filesystem_runtime(
    *,
    profile_path: Path,
    plan_payload: Mapping[str, object],
    plan: TransitionPlan,
    execution: Mapping[str, object],
) -> Mapping[str, object]:
    """Run one explicit local filesystem transition runtime closure."""
    profile = _mapping(plan_payload.get('profile'))
    selected = _mapping(plan_payload.get('selected'))
    root = _runtime_root(profile_path, profile)
    sink_ref = _evidence_sink_ref(selected, profile)
    evidence = _evidence_bundle(plan, selected=selected, execution=execution)
    run = build_transition_run(
        plan=plan,
        status='succeeded',
        backend_refs=('transition.runtime.local-filesystem',),
        evidence_bundle=evidence,
        metadata=_base_run_metadata(execution),
    )
    outcome = build_transition_outcome(
        run=run,
        status='succeeded',
        evidence_bundle=evidence,
        chronicle_event=_chronicle_event(plan, execution=execution),
        notes='local filesystem runtime completed without provider execution or mutation',
        metadata=_base_outcome_metadata(root=root, sink_ref=sink_ref),
    )
    adapters = GovernanceRuntimeAdapters(
        state_scanner=FilesystemStateScanner(
            root,
            sink_ref=_join_sink(sink_ref, 'state'),
        ),
        advice_producer=FilesystemAdviceProducer(
            root,
            sink_ref=_join_sink(sink_ref, 'advice'),
        ),
        proof_runner=CommandProofRunner(
            root,
            sink_ref=_join_sink(sink_ref, 'proofs'),
            commands=selected.get('command_refs') or profile.get('command_refs') or (),
        ),
        evidence_publisher=FilesystemEvidencePublisher(
            root,
            sink_ref=_join_sink(sink_ref, 'bundles'),
        ),
        chronicle_publisher=FilesystemChroniclePublisher(
            root,
            sink_ref=_join_sink(sink_ref, 'chronicle'),
        ),
        projection_publisher=FilesystemProjectionPublisher(
            root,
            sink_ref=_join_sink(sink_ref, 'projections'),
        ),
    )
    adapter_result = run_governance_runtime_adapters(outcome, adapters)
    if adapter_result.is_failure():
        error = cast(
            'GovernanceError',
            adapter_result.fold(lambda failure: failure, lambda _value: None),
        )
        return {
            'status': 'failed',
            'root': str(root),
            'sink_ref': sink_ref,
            'outcome': _failed_outcome(outcome, error),
            'error': _error_payload(error),
        }
    return {
        'status': 'succeeded',
        'root': str(root),
        'sink_ref': sink_ref,
        'outcome': apply_governance_runtime_adapter_result(
            outcome,
            adapter_result.unwrap(),
        ),
        'error': {},
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_root(profile_path: Path, profile: Mapping[str, object]) -> Path:
    roots = _tokens(profile.get('root_refs'))
    root_ref = roots[0] if roots else '.'
    root = Path(root_ref)
    if root.is_absolute():
        return root
    return (profile_path.parent / root).resolve()


def _evidence_sink_ref(
    selected: Mapping[str, object],
    profile: Mapping[str, object],
) -> str:
    refs = _tokens(selected.get('evidence_sink_refs')) or _tokens(profile.get('evidence_sink_refs'))
    if refs:
        return refs[0]
    return DEFAULT_LOCAL_TRANSITION_EVIDENCE_SINK


def _evidence_bundle(
    plan: TransitionPlan,
    *,
    selected: Mapping[str, object],
    execution: Mapping[str, object],
) -> EvidenceBundle:
    transition_id = transition_contract_id(plan.transition_contract.to_dict())
    effect_level = _effect_level(execution)
    return build_evidence_bundle(
        transition_id=transition_id,
        proof_set_ids=plan.proof_set_ids,
        artifact_refs=[artifact.artifact_id for artifact in plan.artifacts],
        replay_commands=selected.get('command_refs') or (),
        summary=f'local filesystem transition {effect_level} evidence',
        metadata={
            'runtime.scope': LOCAL_FILESYSTEM_RUNTIME_CLOSURE,
            'runtime.effect_level': effect_level,
            'runtime.transaction_id': _transaction_id(execution),
            'provider.executed': False,
            'provider.persisted': False,
            'mutation.executed': False,
        },
    )


def _chronicle_event(
    plan: TransitionPlan,
    *,
    execution: Mapping[str, object],
) -> Mapping[str, object]:
    transition_id = transition_contract_id(plan.transition_contract.to_dict())
    effect_level = _effect_level(execution)
    return {
        'event': f'transition.local.{effect_level}',
        'transition_id': transition_id,
        'plan_id': plan.plan_id,
        'profile_id': plan.profile_id,
        'pack_id': plan.pack_id,
        'mode': plan.mode,
        'effect_level': effect_level,
        'runtime_scope': LOCAL_FILESYSTEM_RUNTIME_CLOSURE,
        'mutation_executed': False,
    }


def _base_run_metadata(execution: Mapping[str, object]) -> Mapping[str, object]:
    return {
        'runtime.scope': LOCAL_FILESYSTEM_RUNTIME_CLOSURE,
        'runtime.effect_level': _effect_level(execution),
        'runtime.execution_status': execution.get('status') or 'unknown',
        'runtime.transaction_id': _transaction_id(execution),
        'proof.executed': False,
        'provider.executed': False,
        'provider.persisted': False,
        'evidence.written': False,
        'chronicle.written': False,
        'projection.published': False,
        'mutation.executed': False,
    }


def _base_outcome_metadata(*, root: Path, sink_ref: str) -> Mapping[str, object]:
    return {
        'runtime.scope': LOCAL_FILESYSTEM_RUNTIME_CLOSURE,
        'runtime.root': str(root),
        'runtime.evidence_sink_ref': sink_ref,
        'provider.executed': False,
        'provider.persisted': False,
        'mutation.executed': False,
    }


def _failed_outcome(outcome: TransitionOutcome, error: object) -> TransitionOutcome:
    error_payload = _error_payload(error)
    evidence_refs = _tokens(error_payload.get('evidence_ref'))
    evidence = outcome.evidence_bundle
    if evidence is not None and evidence_refs:
        evidence = build_evidence_bundle(
            bundle_id=evidence.bundle_id,
            transition_id=evidence.transition_id,
            status='failed',
            proof_set_ids=evidence.proof_set_ids,
            artifact_refs=evidence.artifact_refs,
            evidence_refs=evidence_refs,
            replay_commands=evidence.replay_commands,
            summary=evidence.summary,
            metadata=evidence.metadata.to_dict(),
        )
    run_metadata = outcome.run.metadata.to_dict()
    run_metadata.update(
        {
            'runtime.error_code': error_payload.get('code') or '',
            'runtime.error_stage': error_payload.get('stage') or '',
            'runtime.error_message': error_payload.get('message') or '',
        }
    )
    failed_run = build_transition_run(
        run_id=outcome.run.run_id,
        plan=outcome.run.plan,
        status='failed',
        backend_refs=outcome.run.backend_refs,
        evidence_bundle=evidence,
        started_at=outcome.run.started_at,
        finished_at=outcome.run.finished_at,
        metadata=run_metadata,
    )
    metadata = outcome.metadata.to_dict()
    metadata.update(
        {
            'runtime.error_code': error_payload.get('code') or '',
            'runtime.error_stage': error_payload.get('stage') or '',
            'runtime.error_message': error_payload.get('message') or '',
        }
    )
    return build_transition_outcome(
        run=failed_run,
        status='failed',
        evidence_bundle=evidence,
        chronicle_event=outcome.chronicle_event.to_dict(),
        notes=str(error_payload.get('message') or 'local filesystem runtime failed'),
        metadata=metadata,
    )


def _error_payload(error: object) -> Mapping[str, object]:
    details = getattr(error, 'details', {})
    to_dict = getattr(details, 'to_dict', None)
    if callable(to_dict):
        details = to_dict()
    details = _mapping(details)
    return {
        'code': str(getattr(error, 'code', '') or ''),
        'message': str(getattr(error, 'message', '') or error or ''),
        'stage': str(getattr(error, 'stage', '') or ''),
        'subject_ids': list(getattr(error, 'subject_ids', ()) or ()),
        'details': details,
        'evidence_ref': details.get('evidence_ref') or '',
    }


def _transaction_id(execution: Mapping[str, object]) -> str:
    transaction = _mapping(execution.get('transaction'))
    return str(transaction.get('transaction_id') or '').strip()


def _effect_level(execution: Mapping[str, object]) -> str:
    return str(execution.get('effect_level') or 'apply').strip() or 'apply'


def _join_sink(sink_ref: str, name: str) -> str:
    return str(Path(sink_ref) / name)


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _tokens(value: object) -> tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)
