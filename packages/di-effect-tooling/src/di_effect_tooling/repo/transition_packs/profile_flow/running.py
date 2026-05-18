"""Controlled transition runs.

Responsibility: create side-effect-constrained run/outcome projections from transition profiles.
Usage: import from transition run CLI and focused tests.
Boundary: controlled run records and explicit local filesystem runtime closure only; no provider
execution, provider persistence, rollback, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_contracts.repo.transitions.runtime.context.workcells import build_transition_workcell
from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.runs import TransitionRun
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run
from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    DEFAULT_TRANSITION_EFFECT_LEVEL,
)
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_LOCAL_FILESYSTEM_EFFECT_LEVELS,
)
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM,
)
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY,
)
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    build_transition_execution_envelope,
)
from di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight import (
    build_transition_mutation_preflight_payload,
)
from di_effect_tooling.repo.transition_packs.profile_flow.planning import (
    build_transition_plan_result,
)
from di_effect_tooling.repo.transition_packs.profile_flow.runtime.context_artifacts import (
    publish_transition_context_artifacts,
)
from di_effect_tooling.repo.transition_packs.profile_flow.runtime.local_filesystem import (
    run_local_transition_filesystem_runtime,
)

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_RUN_SCHEMA_VERSION = 'di-effect.transition-run.v1'
TRANSITION_CONTEXT_CAPSULE_SCHEMA_VERSION = 'di-effect.transition-context-capsule.v1'
TRANSITION_RUN_SCOPE = 'controlled-transaction-run'
_SUPPORTED_RUN_MODES = ('observe', 'advise')
_TRANSITION_CONTEXT_REFS_EMPTY = {
    'workcell_refs': [],
    'capsule_refs': [],
}

# ============================================================================
# Public API
# ============================================================================


def run_transition_profile_path(
    path: Path,
    *,
    kind: str = TRANSITION_PROFILE_KIND_AUTO,
    pack_id: str = '',
    mode: str = '',
    effect_level: str = '',
    filesystem_runtime: bool = False,
) -> Mapping[str, object]:
    """Return a controlled transition run payload for one profile."""
    selected_mode = str(mode or '').strip().lower()
    if selected_mode and selected_mode not in _SUPPORTED_RUN_MODES:
        message = f'unsupported controlled transition run mode: {selected_mode}'
        raise ValueError(message)
    plan_payload, plan = build_transition_plan_result(
        path,
        kind=kind,
        pack_id=pack_id,
        mode=selected_mode,
    )
    runtime_closure = (
        TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM
        if filesystem_runtime
        else TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY
    )
    execution = build_transition_execution_envelope(
        plan_payload,
        effect_level=effect_level or DEFAULT_TRANSITION_EFFECT_LEVEL,
        runtime_closure=runtime_closure,
    )
    if plan is None:
        return _run_payload(
            plan_payload=plan_payload,
            execution=execution,
            run=None,
            outcome=None,
            status='warning',
            runtime_result={},
        )
    run_status = 'blocked' if execution.get('status') == 'blocked' else 'succeeded'
    runtime_result = {}
    if _should_run_local_filesystem_runtime(execution):
        runtime_result = run_local_transition_filesystem_runtime(
            profile_path=path,
            plan_payload=plan_payload,
            plan=plan,
            execution=execution,
        )
        outcome = cast(TransitionOutcome, runtime_result.get('outcome'))
        run = outcome.run
        run_status = str(runtime_result.get('status') or getattr(outcome, 'status', '') or 'failed')
    else:
        metadata = _side_effect_metadata(execution=execution)
        run = build_transition_run(
            plan=plan,
            status=run_status,
            backend_refs=(),
            metadata=metadata,
        )
        outcome = build_transition_outcome(
            run=run,
            status=run_status,
            notes=_outcome_notes(execution),
            metadata=metadata,
        )
    return _run_payload(
        plan_payload=plan_payload,
        execution=execution,
        run=run,
        outcome=outcome,
        status=run_status,
        runtime_result=runtime_result,
    )


def transition_run_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable controlled run lines."""
    selected = _mapping(payload.get('selected'))
    run = _mapping(payload.get('run'))
    outcome = _mapping(payload.get('outcome'))
    context_refs = _mapping(payload.get('transition_context_refs'))
    lines = [
        'schema: {}'.format(payload.get('schema_version') or TRANSITION_RUN_SCHEMA_VERSION),
        'scope: {}'.format(payload.get('scope') or TRANSITION_RUN_SCOPE),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'effect_level: {}'.format(payload.get('effect_level') or DEFAULT_TRANSITION_EFFECT_LEVEL),
        'runtime_closure: {}'.format(
            payload.get('runtime_closure') or TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY
        ),
        'profile: {} rail={} pack={} mode={}'.format(
            selected.get('profile_id') or 'profile.default',
            selected.get('rail') or '-',
            selected.get('pack_id') or '-',
            selected.get('mode') or 'observe',
        ),
        'run: {}'.format(run.get('run_id') or '-'),
        'outcome: {}'.format(outcome.get('status') or '-'),
        f'transaction: {_transaction_status(payload)}',
        'mutation_preflight: {}'.format(
            _mapping(payload.get('mutation_preflight')).get('status') or 'blocked'
        ),
        'context_refs: workcell={} capsule={}'.format(
            len(_sequence(context_refs.get('workcell_refs'))),
            len(_sequence(context_refs.get('capsule_refs'))),
        ),
        f'side_effects: {_side_effect_summary(payload)}',
    ]
    return tuple(lines)


def transition_context_capsule(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return one compact agent-facing transition context capsule."""
    workcell = _mapping(payload.get('transition_workcell'))
    selected = _mapping(payload.get('selected'))
    execution = _mapping(payload.get('execution'))
    diagnostics = _mapping(execution.get('diagnostics'))
    mutation_preflight = _mapping(payload.get('mutation_preflight'))
    provider_membrane = _mapping(payload.get('provider_membrane'))
    semantics = _mapping(workcell.get('semantics'))
    context_refs = _mapping(payload.get('transition_context_refs'))
    return {
        'schema_version': TRANSITION_CONTEXT_CAPSULE_SCHEMA_VERSION,
        'scope': 'transition-agent-context-capsule',
        'status': payload.get('status') or 'unknown',
        'rail': workcell.get('rail') or selected.get('rail') or '',
        'pack_id': workcell.get('pack_id') or selected.get('pack_id') or '',
        'profile_id': workcell.get('profile_id') or selected.get('profile_id') or '',
        'mode': workcell.get('mode') or selected.get('mode') or '',
        'effect_level': payload.get('effect_level') or '',
        'runtime_closure': payload.get('runtime_closure') or '',
        'plan_id': workcell.get('plan_id') or _mapping(payload.get('plan')).get('plan_id') or '',
        'run_id': workcell.get('run_id') or _mapping(payload.get('run')).get('run_id') or '',
        'subject_refs': list(_sequence(workcell.get('subject_refs'))),
        'contract_refs': list(_sequence(workcell.get('contract_refs'))),
        'proof_set_ids': list(_sequence(workcell.get('proof_set_ids'))),
        'evidence_refs': list(_sequence(workcell.get('evidence_refs'))),
        'state_refs': list(_sequence(workcell.get('state_refs'))),
        'advice_refs': list(_sequence(workcell.get('advice_refs'))),
        'provider_membrane': {
            'status': provider_membrane.get('status') or 'provider-blocked',
            'provider_execution_supported': bool(
                provider_membrane.get('provider_execution_supported')
            ),
            'provider_persistence_supported': bool(
                provider_membrane.get('provider_persistence_supported')
            ),
            'mutation_supported': bool(provider_membrane.get('mutation_supported')),
        },
        'semantics': {
            'state_did_scan': bool(semantics.get('state_did_scan')),
            'advice_did_run': bool(semantics.get('advice_did_run')),
            'proof_did_run': bool(semantics.get('proof_did_run')),
            'provider_execution_did_run': bool(semantics.get('provider_execution_did_run')),
            'evidence_did_write': bool(semantics.get('evidence_did_write')),
            'chronicle_did_write': bool(semantics.get('chronicle_did_write')),
            'projection_did_publish': bool(semantics.get('projection_did_publish')),
            'mutation_did_run': bool(semantics.get('mutation_did_run')),
        },
        'mutation_gate': {
            'status': mutation_preflight.get('status') or 'blocked',
            'blockers': list(_sequence(mutation_preflight.get('blockers'))),
            'mutation_executed': bool(mutation_preflight.get('mutation_executed')),
        },
        'next_action': _transition_capsule_next_action(
            status=str(payload.get('status') or ''),
            diagnostics=diagnostics,
            mutation_preflight=mutation_preflight,
        ),
        'deep_context_refs': {
            'profile_path': _mapping(payload.get('plan_payload')).get('profile_path') or '',
            'workcell_refs': list(_sequence(context_refs.get('workcell_refs'))),
            'capsule_refs': list(_sequence(context_refs.get('capsule_refs'))),
            'workcell_schema': workcell.get('schema_version') or '',
            'chronicle_event': workcell.get('chronicle_event') or {},
        },
    }


def transition_context_capsule_summary_lines(
    payload: Mapping[str, object],
) -> Tuple[str, ...]:
    """Return compact human-readable transition capsule lines."""
    capsule = transition_context_capsule(payload)
    provider_membrane = _mapping(capsule.get('provider_membrane'))
    semantics = _mapping(capsule.get('semantics'))
    next_action = _mapping(capsule.get('next_action'))
    deep_context_refs = _mapping(capsule.get('deep_context_refs'))
    return (
        'schema: {}'.format(
            capsule.get('schema_version') or TRANSITION_CONTEXT_CAPSULE_SCHEMA_VERSION
        ),
        'scope: {}'.format(capsule.get('scope') or 'transition-agent-context-capsule'),
        'status: {}'.format(capsule.get('status') or 'unknown'),
        'profile: {} rail={} pack={} mode={}'.format(
            capsule.get('profile_id') or 'profile.default',
            capsule.get('rail') or '-',
            capsule.get('pack_id') or '-',
            capsule.get('mode') or 'observe',
        ),
        'effect: {} closure={}'.format(
            capsule.get('effect_level') or '',
            capsule.get('runtime_closure') or '',
        ),
        'subjects: {}'.format(_summary_tokens(capsule.get('subject_refs'))),
        'proofs: {}'.format(_summary_tokens(capsule.get('proof_set_ids'))),
        'evidence_refs: {}'.format(len(_sequence(capsule.get('evidence_refs')))),
        'context_refs: workcell={} capsule={}'.format(
            len(_sequence(deep_context_refs.get('workcell_refs'))),
            len(_sequence(deep_context_refs.get('capsule_refs'))),
        ),
        'observe_advise_refs: state={} advice={}'.format(
            len(_sequence(capsule.get('state_refs'))),
            len(_sequence(capsule.get('advice_refs'))),
        ),
        'provider_membrane: status={} provider={} mutation={}'.format(
            provider_membrane.get('status') or 'provider-blocked',
            bool(provider_membrane.get('provider_execution_supported')),
            bool(provider_membrane.get('mutation_supported')),
        ),
        'observe_advise: state={} advice={}'.format(
            str(bool(semantics.get('state_did_scan'))).lower(),
            str(bool(semantics.get('advice_did_run'))).lower(),
        ),
        'semantics: proof={} evidence={} mutation={}'.format(
            str(bool(semantics.get('proof_did_run'))).lower(),
            str(bool(semantics.get('evidence_did_write'))).lower(),
            str(bool(semantics.get('mutation_did_run'))).lower(),
        ),
        'next_action: {}'.format(next_action.get('summary') or '-'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_payload(
    *,
    plan_payload: Mapping[str, object],
    execution: Mapping[str, object],
    run: Optional[TransitionRun],
    outcome: Optional[TransitionOutcome],
    status: str,
    runtime_result: Mapping[str, object],
) -> Mapping[str, object]:
    selected = _mapping(plan_payload.get('selected'))
    posture = _runtime_posture(execution=execution, run=run, outcome=outcome)
    payload = {
        'schema_version': TRANSITION_RUN_SCHEMA_VERSION,
        'scope': TRANSITION_RUN_SCOPE,
        'status': status,
        'effect_level': execution.get('effect_level') or DEFAULT_TRANSITION_EFFECT_LEVEL,
        'runtime_closure': execution.get('runtime_closure')
        or TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY,
        'selected': selected,
        'plan': _mapping(plan_payload.get('plan')),
        'execution': execution,
        'provider_membrane': _mapping(execution.get('provider_membrane')),
        'run': _run_record(run),
        'outcome': _outcome_record(outcome),
        'transition_workcell': _transition_workcell_record(
            execution=execution,
            run=run,
            outcome=outcome,
        ),
        'runtime_posture': posture,
        'mutation_preflight': build_transition_mutation_preflight_payload(
            plan_payload=plan_payload,
            execution=execution,
        ),
        'local_runtime': _local_runtime_payload(runtime_result),
        'transition_context_refs': dict(_TRANSITION_CONTEXT_REFS_EMPTY),
        'diagnostics': plan_payload.get('diagnostics') or {},
        'plan_payload': plan_payload,
    }
    context_refs = publish_transition_context_artifacts(
        payload=payload,
        runtime_result=runtime_result,
        capsule_builder=transition_context_capsule,
    )
    if context_refs:
        payload['transition_context_refs'] = context_refs
        local_runtime = dict(_mapping(payload.get('local_runtime')))
        local_runtime.update(context_refs)
        payload['local_runtime'] = local_runtime
    return payload


def _run_record(run: Optional[TransitionRun]) -> Mapping[str, object]:
    if run is None:
        return {}
    return {
        'run_id': run.run_id,
        'status': run.status,
        'plan_id': run.plan.plan_id,
        'backend_refs': list(run.backend_refs),
        'evidence_bundle': _evidence_record(run.evidence_bundle),
        'started_at': run.started_at,
        'finished_at': run.finished_at,
        'metadata': run.metadata.to_dict(),
    }


def _outcome_record(outcome: Optional[TransitionOutcome]) -> Mapping[str, object]:
    if outcome is None:
        return {}
    return {
        'status': outcome.status,
        'notes': outcome.notes,
        'evidence_bundle': _evidence_record(outcome.evidence_bundle),
        'chronicle_event': outcome.chronicle_event.to_dict(),
        'metadata': outcome.metadata.to_dict(),
    }


def _transition_workcell_record(
    *,
    execution: Mapping[str, object],
    run: Optional[TransitionRun],
    outcome: Optional[TransitionOutcome],
) -> Mapping[str, object]:
    plan = getattr(run, 'plan', None)
    if plan is None:
        return {}
    return build_transition_workcell(
        plan=plan,
        execution=execution,
        run=run,
        outcome=outcome,
    )


def _side_effect_metadata(*, execution: Mapping[str, object]) -> Mapping[str, object]:
    return {
        'runtime.scope': TRANSITION_RUN_SCOPE,
        'runtime.effect_level': execution.get('effect_level') or DEFAULT_TRANSITION_EFFECT_LEVEL,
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


def _runtime_posture(
    *,
    execution: Mapping[str, object],
    run: Optional[TransitionRun],
    outcome: Optional[TransitionOutcome],
) -> Mapping[str, object]:
    flags = _actual_side_effects(run=run, outcome=outcome)
    return {
        'supported_modes': list(_SUPPORTED_RUN_MODES),
        'supported_effect_levels': list(_sequence(execution.get('supported_effect_levels'))),
        'unsupported_effect_levels': list(_sequence(execution.get('unsupported_effect_levels'))),
        'unsupported_actions': [
            'block',
            'auto',
            'mutation',
            'rollback',
            'provider_execution',
            'provider_persistence',
        ],
        'did_scan_state': flags.get('state') is True,
        'did_produce_advice': flags.get('advice') is True,
        'did_execute_proofs': flags.get('proof') is True,
        'did_execute_provider': flags.get('provider') is True,
        'did_write_evidence': flags.get('evidence') is True,
        'did_write_chronicle': flags.get('chronicle') is True,
        'did_publish_projection': flags.get('projection') is True,
        'did_mutate': flags.get('mutation') is True,
    }


def _actual_side_effects(
    *,
    run: Optional[TransitionRun],
    outcome: Optional[TransitionOutcome],
) -> Mapping[str, bool]:
    run_metadata = _object_metadata(run)
    outcome_metadata = _object_metadata(outcome)
    return {
        'state': bool(run_metadata.get('scanner.executed') or outcome_metadata.get('scanner.refs')),
        'advice': bool(run_metadata.get('advice.executed') or outcome_metadata.get('advice.refs')),
        'proof': bool(run_metadata.get('proof.executed')),
        'provider': bool(run_metadata.get('provider.executed')),
        'evidence': bool(
            outcome_metadata.get('evidence.refs')
            or run_metadata.get('evidence_publisher.executed')
            or run_metadata.get('evidence.written')
        ),
        'chronicle': bool(
            outcome_metadata.get('chronicle.refs')
            or run_metadata.get('chronicle_publisher.executed')
            or run_metadata.get('chronicle.written')
        ),
        'projection': bool(
            outcome_metadata.get('projection.refs')
            or run_metadata.get('projection_publisher.executed')
            or run_metadata.get('projection.published')
        ),
        'mutation': bool(run_metadata.get('mutation.executed')),
    }


def _side_effect_summary(payload: Mapping[str, object]) -> str:
    posture = _mapping(payload.get('runtime_posture'))
    values = (
        ('proof', bool(posture.get('did_execute_proofs'))),
        ('provider', bool(posture.get('did_execute_provider'))),
        ('evidence', bool(posture.get('did_write_evidence'))),
        ('chronicle', bool(posture.get('did_write_chronicle'))),
        ('projection', bool(posture.get('did_publish_projection'))),
        ('mutation', bool(posture.get('did_mutate'))),
        ('state', bool(posture.get('did_scan_state'))),
        ('advice', bool(posture.get('did_produce_advice'))),
    )
    return ' '.join(f'{name}={str(value).lower()}' for name, value in values)


def _local_runtime_payload(runtime_result: Mapping[str, object]) -> Mapping[str, object]:
    if not runtime_result:
        return {}
    return {
        'status': runtime_result.get('status') or 'unknown',
        'root': runtime_result.get('root') or '',
        'sink_ref': runtime_result.get('sink_ref') or '',
        'workcell_refs': [],
        'capsule_refs': [],
        'error': runtime_result.get('error') or {},
    }


def _evidence_record(evidence: Optional[EvidenceBundle]) -> Mapping[str, object]:
    if evidence is None:
        return {}
    return {
        'bundle_id': evidence.bundle_id,
        'transition_id': evidence.transition_id,
        'status': evidence.status,
        'proof_set_ids': list(evidence.proof_set_ids),
        'artifact_refs': list(evidence.artifact_refs),
        'evidence_refs': list(evidence.evidence_refs),
        'replay_commands': list(evidence.replay_commands),
        'summary': evidence.summary,
        'metadata': evidence.metadata.to_dict(),
    }


def _should_run_local_filesystem_runtime(execution: Mapping[str, object]) -> bool:
    return (
        execution.get('status') == 'succeeded'
        and execution.get('effect_level') in TRANSITION_LOCAL_FILESYSTEM_EFFECT_LEVELS
        and execution.get('runtime_closure') == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM
    )


def _object_metadata(value: object) -> Mapping[str, object]:
    metadata = getattr(value, 'metadata', None)
    to_dict = getattr(metadata, 'to_dict', None)
    if callable(to_dict):
        return to_dict()
    return {}


def _outcome_notes(execution: Mapping[str, object]) -> str:
    diagnostics = _mapping(execution.get('diagnostics'))
    message = str(diagnostics.get('message') or '').strip()
    if message:
        return message
    return 'controlled transition run completed without proof or provider side effects'


def _transaction_status(payload: Mapping[str, object]) -> str:
    execution = _mapping(payload.get('execution'))
    transaction = _mapping(execution.get('transaction'))
    status = str(transaction.get('status') or '').strip()
    transaction_id = str(transaction.get('transaction_id') or '').strip()
    if status and transaction_id:
        return f'{status} {transaction_id}'
    return status or '-'


def _transaction_id(execution: Mapping[str, object]) -> str:
    transaction = _mapping(execution.get('transaction'))
    return str(transaction.get('transaction_id') or '').strip()


def _transition_capsule_next_action(
    *,
    status: str,
    diagnostics: Mapping[str, object],
    mutation_preflight: Mapping[str, object],
) -> Mapping[str, object]:
    blockers = _sequence(mutation_preflight.get('blockers'))
    diagnostic_message = str(diagnostics.get('message') or '').strip()
    if status == 'blocked':
        summary = diagnostic_message or 'resolve transition execution blocker'
        kind = 'blocked'
    elif blockers:
        summary = 'continue with observe/advise only; mutation remains blocked'
        kind = 'continue'
    else:
        summary = 'use workcell evidence refs for the next governed step'
        kind = 'continue'
    return {
        'kind': kind,
        'summary': summary,
        'requires_human': status == 'blocked',
        'mutation_blocker_count': len(blockers),
    }


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Tuple[object, ...]:
    if isinstance(value, (list, tuple)):
        return tuple(value)
    return ()


def _summary_tokens(value: object) -> str:
    tokens = [str(item).strip() for item in _sequence(value) if str(item).strip()]
    if not tokens:
        return '-'
    return ','.join(tokens)
