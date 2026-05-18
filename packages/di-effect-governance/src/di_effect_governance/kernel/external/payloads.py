"""External governance runtime payload projection helpers.

Responsibility: project observe/advise transition outcomes into stable CLI payloads.
Usage: import from external governance CLI, tests, and future MCP projection surfaces.
Boundary: serialization-friendly projection only; no profile loading, IO, mutation, or adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome

# ============================================================================
# Types and Constants
# ============================================================================

GATE_A_SCHEMA_VERSION = 'transition-runtime.gate-a.v1'
SUPPORTED_GATE_A_MODES = ('observe', 'advise')
UNSUPPORTED_GATE_A_MODES = ('block', 'auto', 'mutation', 'rollback')

_ADAPTER_METADATA_KEYS: Tuple[Tuple[str, str], ...] = (
    ('scanner', 'scanner.refs'),
    ('advice', 'advice.refs'),
    ('proof', 'proof.refs'),
    ('evidence', 'evidence.refs'),
    ('chronicle', 'chronicle.refs'),
    ('projection', 'projection.refs'),
)

# ============================================================================
# Public API
# ============================================================================


def external_governance_outcome_payload(outcome: TransitionOutcome) -> Mapping[str, object]:
    """Return the stable Gate A payload for one external governance outcome."""
    evidence = outcome.evidence_bundle
    run_metadata = outcome.run.metadata.to_dict()
    adapter_refs = _adapter_refs(outcome.metadata.to_dict())
    evidence_refs = list(evidence.evidence_refs) if evidence is not None else []
    return {
        'schema_version': GATE_A_SCHEMA_VERSION,
        'status': outcome.status,
        'notes': outcome.notes,
        'run_id': outcome.run.run_id,
        'plan_id': outcome.run.plan.plan_id,
        'mode': outcome.run.plan.mode,
        'profile_id': outcome.run.plan.profile_id,
        'pack_id': outcome.run.plan.pack_id,
        'subject_ids': outcome.run.plan.transition_contract.to_dict().get('subject_ids', []),
        'proof_set_ids': list(evidence.proof_set_ids) if evidence is not None else [],
        'evidence_refs': evidence_refs,
        'backend_refs': list(outcome.run.backend_refs),
        'adapter_refs': adapter_refs,
        'evidence': _evidence_payload(evidence),
        'runtime': _runtime_payload(run_metadata, adapter_refs=adapter_refs),
        'chronicle_event': outcome.chronicle_event.to_dict(),
        'metadata': outcome.metadata.to_dict(),
    }


def external_governance_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable Gate A summary lines."""
    runtime = _mapping(payload.get('runtime'))
    evidence_refs = _tokens(payload.get('evidence_refs'))
    lines = [
        'schema: {}'.format(payload.get('schema_version') or GATE_A_SCHEMA_VERSION),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'profile: {} mode: {}'.format(
            payload.get('profile_id') or 'profile.default',
            payload.get('mode') or 'observe',
        ),
        'subjects: {}'.format(', '.join(_tokens(payload.get('subject_ids'))) or '(none)'),
        f'evidence_refs: {len(evidence_refs)}',
        'mutation: supported={} executed={}'.format(
            bool(runtime.get('mutation_supported')),
            bool(runtime.get('mutation_executed')),
        ),
        'proof: executed={}'.format(bool(runtime.get('proof_executed'))),
        'local_runtime: filesystem={} advice={} evidence={} chronicle={} projection={}'.format(
            bool(runtime.get('local_filesystem_runtime')),
            bool(runtime.get('advice_produced')),
            bool(runtime.get('evidence_written')),
            bool(runtime.get('chronicle_written')),
            bool(runtime.get('projection_published')),
        ),
    ]
    if evidence_refs:
        lines.append(f'first_evidence_ref: {evidence_refs[0]}')
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_payload(
    run_metadata: Mapping[str, object],
    *,
    adapter_refs: Mapping[str, object],
) -> Mapping[str, object]:
    return {
        'scope': str(run_metadata.get('runtime.scope') or 'planning'),
        'supported_modes': list(SUPPORTED_GATE_A_MODES),
        'unsupported_modes': list(UNSUPPORTED_GATE_A_MODES),
        'local_filesystem_runtime': any(_tokens(value) for value in adapter_refs.values()),
        'mutation_supported': False,
        'mutation_executed': bool(run_metadata.get('mutation.executed')),
        'block_supported': False,
        'auto_supported': False,
        'rollback_supported': False,
        'advice_produced': bool(_tokens(adapter_refs.get('advice'))),
        'proof_executed': bool(run_metadata.get('proof.executed')),
        'evidence_written': bool(_tokens(adapter_refs.get('evidence'))),
        'chronicle_written': bool(_tokens(adapter_refs.get('chronicle'))),
        'projection_published': bool(_tokens(adapter_refs.get('projection'))),
    }


def _evidence_payload(evidence: Optional[EvidenceBundle]) -> Mapping[str, object]:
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


def _adapter_refs(metadata: Mapping[str, object]) -> Mapping[str, object]:
    refs: Dict[str, object] = {}
    for label, key in _ADAPTER_METADATA_KEYS:
        refs[label] = _tokens(metadata.get(key))
    return refs


def _tokens(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value if str(item or '').strip())
    return (str(value),)


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}
