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
        'chronicle_event': outcome.chronicle_event.to_dict() if outcome is not None else {},
        'semantics': {
            'provider_execution_supported': bool(side_effects.get('will_provider')),
            'provider_execution_did_run': bool(run_metadata.get('provider.executed')),
            'provider_persistence_did_run': bool(run_metadata.get('provider.persisted')),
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
        return value
    return {}
