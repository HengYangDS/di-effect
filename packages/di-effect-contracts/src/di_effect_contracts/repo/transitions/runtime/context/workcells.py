"""Transition workcell projections.

Responsibility: project plan, run, outcome, evidence, and chronicle fields into one compact
transition workcell.
Usage: import from runtime and CLI surfaces that need one governance/capability consumption shape.
Boundary: projection only; no execution, proof IO, provider IO, or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan
from di_effect_contracts.repo.transitions.runtime.runs import TransitionRun

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_WORKCELL_SCHEMA_VERSION = 'di-effect.transition-workcell.v1'
TRANSITION_WORKCELL_MODEL = 'Declare -> Compile -> Run -> Prove -> Evolve'

# ============================================================================
# Public API
# ============================================================================


def build_transition_workcell(
    *,
    plan: TransitionPlan,
    execution: Optional[Mapping[str, object]] = None,
    run: Optional[TransitionRun] = None,
    outcome: Optional[TransitionOutcome] = None,
) -> Mapping[str, object]:
    """Return one compact transition workcell projection."""
    execution = _mapping(execution)
    transition_contract = plan.transition_contract.to_dict()
    evidence = outcome.evidence_bundle if outcome is not None else None
    run_metadata = run.metadata.to_dict() if run is not None else {}
    outcome_metadata = outcome.metadata.to_dict() if outcome is not None else {}
    side_effects = _mapping(execution.get('side_effects'))
    return {
        'schema_version': TRANSITION_WORKCELL_SCHEMA_VERSION,
        'model': TRANSITION_WORKCELL_MODEL,
        'rail': _metadata_text(plan, 'profile.rail') or _metadata_text(plan, 'pack.rail'),
        'pack_id': plan.pack_id,
        'profile_id': plan.profile_id,
        'mode': plan.mode,
        'effect_level': str(execution.get('effect_level') or ''),
        'runtime_closure': str(execution.get('runtime_closure') or ''),
        'plan_id': plan.plan_id,
        'run_id': run.run_id if run is not None else '',
        'status': _status(run=run, outcome=outcome, execution=execution),
        'subject_refs': list(transition_contract.get('subject_ids') or []),
        'contract_refs': list(transition_contract.get('contract_ids') or []),
        'artifact_refs': [artifact.artifact_id for artifact in plan.artifacts],
        'proof_set_ids': list(plan.proof_set_ids),
        'evidence_refs': list(evidence.evidence_refs) if evidence is not None else [],
        'state_refs': list(_tokens(outcome_metadata.get('scanner.refs'))),
        'advice_refs': list(_tokens(outcome_metadata.get('advice.refs'))),
        'chronicle_event': outcome.chronicle_event.to_dict() if outcome is not None else {},
        'provider_membrane': _mapping(execution.get('provider_membrane')),
        'semantics': {
            'provider_execution_supported': bool(side_effects.get('will_provider')),
            'provider_execution_did_run': bool(run_metadata.get('provider.executed')),
            'provider_persistence_did_run': bool(run_metadata.get('provider.persisted')),
            'state_did_scan': bool(
                outcome_metadata.get('scanner.refs') or run_metadata.get('scanner.executed')
            ),
            'advice_did_run': bool(
                outcome_metadata.get('advice.refs') or run_metadata.get('advice.executed')
            ),
            'proof_did_run': bool(run_metadata.get('proof.executed')),
            'evidence_did_write': bool(
                outcome_metadata.get('evidence.refs')
                or run_metadata.get('evidence_publisher.executed')
            ),
            'chronicle_did_write': bool(
                outcome_metadata.get('chronicle.refs')
                or run_metadata.get('chronicle_publisher.executed')
            ),
            'projection_did_publish': bool(
                outcome_metadata.get('projection.refs')
                or run_metadata.get('projection_publisher.executed')
            ),
            'mutation_did_run': bool(run_metadata.get('mutation.executed')),
        },
    }


def transition_workcell_summary_lines(workcell: Mapping[str, object]) -> tuple:
    """Return compact human-readable workcell lines."""
    semantics = _mapping(workcell.get('semantics'))
    membrane = _mapping(workcell.get('provider_membrane'))
    return (
        'schema: {}'.format(workcell.get('schema_version') or TRANSITION_WORKCELL_SCHEMA_VERSION),
        'model: {}'.format(workcell.get('model') or TRANSITION_WORKCELL_MODEL),
        'status: {}'.format(workcell.get('status') or 'unknown'),
        'profile: {} rail={} pack={} mode={}'.format(
            workcell.get('profile_id') or 'profile.default',
            workcell.get('rail') or '-',
            workcell.get('pack_id') or '-',
            workcell.get('mode') or 'observe',
        ),
        'effect: {} closure={}'.format(
            workcell.get('effect_level') or '',
            workcell.get('runtime_closure') or '',
        ),
        'plan: {} run: {}'.format(
            workcell.get('plan_id') or '-',
            workcell.get('run_id') or '-',
        ),
        'subjects: {}'.format(_summary_tokens(workcell.get('subject_refs'))),
        'contracts: {}'.format(_summary_tokens(workcell.get('contract_refs'))),
        'proofs: {}'.format(_summary_tokens(workcell.get('proof_set_ids'))),
        'evidence_refs: {}'.format(len(_tokens(workcell.get('evidence_refs')))),
        'observe_advise_refs: state={} advice={}'.format(
            len(_tokens(workcell.get('state_refs'))),
            len(_tokens(workcell.get('advice_refs'))),
        ),
        'observe_advise: state={} advice={}'.format(
            str(bool(semantics.get('state_did_scan'))).lower(),
            str(bool(semantics.get('advice_did_run'))).lower(),
        ),
        'provider_membrane: status={} provider={} persistence={} mutation={}'.format(
            membrane.get('status') or 'provider-blocked',
            bool(membrane.get('provider_execution_supported')),
            bool(membrane.get('provider_persistence_supported')),
            bool(membrane.get('mutation_supported')),
        ),
        'side_effects: proof={} provider={} evidence={} chronicle={} projection={} mutation={}'.format(
            str(bool(semantics.get('proof_did_run'))).lower(),
            str(bool(semantics.get('provider_execution_did_run'))).lower(),
            str(bool(semantics.get('evidence_did_write'))).lower(),
            str(bool(semantics.get('chronicle_did_write'))).lower(),
            str(bool(semantics.get('projection_did_publish'))).lower(),
            str(bool(semantics.get('mutation_did_run'))).lower(),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _status(
    *,
    run: Optional[TransitionRun],
    outcome: Optional[TransitionOutcome],
    execution: Mapping[str, object],
) -> str:
    if outcome is not None:
        return outcome.status
    if run is not None:
        return run.status
    return str(execution.get('status') or '')


def _metadata_text(plan: TransitionPlan, key: str) -> str:
    return str(plan.metadata.to_dict().get(key) or '').strip()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _summary_tokens(value: object) -> str:
    tokens = _tokens(value)
    if not tokens:
        return '-'
    return ','.join(tokens)


def _tokens(value: object) -> tuple:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)
