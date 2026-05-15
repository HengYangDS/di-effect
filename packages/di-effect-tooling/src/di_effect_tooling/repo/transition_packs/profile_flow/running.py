"""Controlled transition runs.

Responsibility: create side-effect-constrained run/outcome projections from transition profiles.
Usage: import from transition run CLI and focused tests.
Boundary: controlled run records and execution envelopes only; no proof execution, provider
execution, provider persistence, Chronicle writing, projection publishing, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Tuple

from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run
from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    DEFAULT_TRANSITION_EFFECT_LEVEL,
)
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    build_transition_execution_envelope,
)
from di_effect_tooling.repo.transition_packs.profile_flow.planning import (
    build_transition_plan_result,
)

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_RUN_SCHEMA_VERSION = 'di-effect.transition-run.v1'
TRANSITION_RUN_SCOPE = 'controlled-transaction-run'
_SUPPORTED_RUN_MODES = ('observe', 'advise')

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
) -> Mapping[str, object]:
    """Return a controlled transition run payload for one profile."""
    selected_mode = str(mode or '').strip().lower()
    if selected_mode and selected_mode not in _SUPPORTED_RUN_MODES:
        message = 'unsupported controlled transition run mode: {}'.format(selected_mode)
        raise ValueError(message)
    plan_payload, plan = build_transition_plan_result(
        path,
        kind=kind,
        pack_id=pack_id,
        mode=selected_mode,
    )
    execution = build_transition_execution_envelope(
        plan_payload,
        effect_level=effect_level or DEFAULT_TRANSITION_EFFECT_LEVEL,
    )
    if plan is None:
        return _run_payload(
            plan_payload=plan_payload,
            execution=execution,
            run=None,
            outcome=None,
            status='warning',
        )
    run_status = 'blocked' if execution.get('status') == 'blocked' else 'succeeded'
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
    )


def transition_run_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable controlled run lines."""
    selected = _mapping(payload.get('selected'))
    run = _mapping(payload.get('run'))
    outcome = _mapping(payload.get('outcome'))
    lines = [
        'schema: {}'.format(payload.get('schema_version') or TRANSITION_RUN_SCHEMA_VERSION),
        'scope: {}'.format(payload.get('scope') or TRANSITION_RUN_SCOPE),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'effect_level: {}'.format(payload.get('effect_level') or DEFAULT_TRANSITION_EFFECT_LEVEL),
        'profile: {} rail={} pack={} mode={}'.format(
            selected.get('profile_id') or 'profile.default',
            selected.get('rail') or '-',
            selected.get('pack_id') or '-',
            selected.get('mode') or 'observe',
        ),
        'run: {}'.format(run.get('run_id') or '-'),
        'outcome: {}'.format(outcome.get('status') or '-'),
        'transaction: {}'.format(_transaction_status(payload)),
        'side_effects: proof=false provider=false evidence=false chronicle=false mutation=false',
    ]
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_payload(
    *,
    plan_payload: Mapping[str, object],
    execution: Mapping[str, object],
    run: object,
    outcome: object,
    status: str,
) -> Mapping[str, object]:
    selected = _mapping(plan_payload.get('selected'))
    return {
        'schema_version': TRANSITION_RUN_SCHEMA_VERSION,
        'scope': TRANSITION_RUN_SCOPE,
        'status': status,
        'effect_level': execution.get('effect_level') or DEFAULT_TRANSITION_EFFECT_LEVEL,
        'selected': selected,
        'plan': _mapping(plan_payload.get('plan')),
        'execution': execution,
        'run': _run_record(run),
        'outcome': _outcome_record(outcome),
        'runtime_posture': {
            'supported_modes': list(_SUPPORTED_RUN_MODES),
            'supported_effect_levels': list(execution.get('supported_effect_levels') or ()),
            'unsupported_effect_levels': list(execution.get('unsupported_effect_levels') or ()),
            'unsupported_actions': [
                'block',
                'auto',
                'mutation',
                'rollback',
                'provider_execution',
                'provider_persistence',
            ],
            'did_execute_proofs': False,
            'did_execute_provider': False,
            'did_write_evidence': False,
            'did_write_chronicle': False,
            'did_publish_projection': False,
            'did_mutate': False,
        },
        'diagnostics': plan_payload.get('diagnostics') or {},
        'plan_payload': plan_payload,
    }


def _run_record(run: object) -> Mapping[str, object]:
    if run is None:
        return {}
    return {
        'run_id': run.run_id,
        'status': run.status,
        'plan_id': run.plan.plan_id,
        'backend_refs': list(run.backend_refs),
        'started_at': run.started_at,
        'finished_at': run.finished_at,
        'metadata': run.metadata.to_dict(),
    }


def _outcome_record(outcome: object) -> Mapping[str, object]:
    if outcome is None:
        return {}
    return {
        'status': outcome.status,
        'notes': outcome.notes,
        'chronicle_event': outcome.chronicle_event.to_dict(),
        'metadata': outcome.metadata.to_dict(),
    }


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
        return '{} {}'.format(status, transaction_id)
    return status or '-'


def _transaction_id(execution: Mapping[str, object]) -> str:
    transaction = _mapping(execution.get('transaction'))
    return str(transaction.get('transaction_id') or '').strip()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return value
    return {}
