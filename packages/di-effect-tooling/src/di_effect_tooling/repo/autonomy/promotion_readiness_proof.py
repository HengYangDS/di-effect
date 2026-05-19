"""Promotion-readiness proof artifact helpers.

Responsibility: persist and read bounded latest promotion-readiness proof evidence.
Usage: called by promotion-readiness CLI and execution capsule surfaces.
Boundary: local autonomy artifact JSON only; no proof execution, branch mutation, provider
execution, rollback, or OpenSpec mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.repo.autonomy.artifacts.base import AUTONOMY_ARTIFACTS_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

PROMOTION_READINESS_PROOF_SCHEMA_VERSION = 'di-effect.autonomy-promotion-readiness-proof.v1'
PROMOTION_READINESS_PROOF_DIR = AUTONOMY_ARTIFACTS_ROOT + '/promotion_readiness'
PROMOTION_READINESS_PROOF_REF = PROMOTION_READINESS_PROOF_DIR + '/latest.json'
_DEFAULT_MAX_OUTPUT_LINES = 3

# ============================================================================
# Public API
# ============================================================================


def record_promotion_readiness_proof(
    payload: Mapping[str, object],
    *,
    command_text: str = '',
) -> Mapping[str, object]:
    """Persist one bounded latest promotion-readiness proof artifact."""
    proof = _proof_payload(payload, command_text=command_text)
    proof_path = _proof_artifact_path(_proof_storage_root(payload))
    write_json_mapping(proof_path, proof, ensure_parent=True, sort_keys=True)
    return {
        'status': 'recorded',
        'proof_ref': PROMOTION_READINESS_PROOF_REF,
        'proof_path': proof_path.as_posix(),
        'proof_status': proof.get('status') or 'unknown',
        'recorded_at': proof.get('recorded_at') or '',
    }


def build_promotion_readiness_proof_ref(
    *,
    root: Path,
    readiness_payload: Mapping[str, object],
    stage: str = 'publication',
) -> Mapping[str, object]:
    """Return a bounded freshness ref for the latest local promotion-readiness proof."""
    proof_path = _proof_artifact_path(root)
    base_ref = {
        'schema_version': PROMOTION_READINESS_PROOF_SCHEMA_VERSION,
        'proof_ref': PROMOTION_READINESS_PROOF_REF,
        'proof_path': proof_path.as_posix(),
        'stage': _normalize_stage(stage),
        'status': 'missing',
        'fresh': False,
        'reason': 'proof-not-recorded',
        'promotion_ready': False,
        'recorded_at': '',
        'generated_at': '',
        'evidence_refs': [],
        'blocking_gate_count': 0,
    }
    if not proof_path.is_file():
        return base_ref
    try:
        proof = load_json_mapping(proof_path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        ref = dict(base_ref)
        ref.update(
            {
                'status': 'invalid',
                'reason': 'proof-unreadable:{}'.format(type(exc).__name__),
            }
        )
        return ref
    return _latest_proof_ref_from_payload(
        proof,
        proof_path=proof_path,
        payload=readiness_payload,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_stage(value: str) -> str:
    token = str(value or '').strip()
    return token if token in ('publication', 'task-closeout') else 'publication'


def _proof_storage_root(payload: Mapping[str, object]) -> Path:
    root_text = str(
        payload.get('promotion_root') or payload.get('primary_root') or payload.get('root') or ''
    ).strip()
    return Path(root_text) if root_text else Path.cwd()


def _proof_artifact_path(root: Path) -> Path:
    return root / PROMOTION_READINESS_PROOF_REF


def _proof_payload(payload: Mapping[str, object], *, command_text: str) -> Dict[str, object]:
    workspace = _mapping(payload.get('workspace'))
    gate_results = [_proof_gate_row(row) for row in _sequence(payload.get('gate_results'))]
    blocking_gates = [str(row) for row in _sequence(payload.get('blocking_gates'))]
    evidence_refs = [str(row) for row in _sequence(payload.get('evidence_refs'))]
    return {
        'schema_version': PROMOTION_READINESS_PROOF_SCHEMA_VERSION,
        'proof_ref': PROMOTION_READINESS_PROOF_REF,
        'recorded_at': utc_now_iso(),
        'generated_at': str(payload.get('generated_at') or ''),
        'command': command_text,
        'stage': str(payload.get('stage') or 'publication'),
        'status': 'passed' if bool(payload.get('promotion_ready')) else 'failed',
        'payload_status': str(payload.get('status') or 'blocked'),
        'promotion_ready': bool(payload.get('promotion_ready')),
        'root': str(payload.get('root') or ''),
        'primary_root': str(payload.get('primary_root') or ''),
        'promotion_root': str(payload.get('promotion_root') or ''),
        'workspace': {
            'branch': str(workspace.get('branch') or ''),
            'head': str(workspace.get('head') or ''),
            'dirty': bool(workspace.get('dirty')),
            'upstream': str(workspace.get('upstream') or ''),
        },
        'blocking_gates': blocking_gates,
        'blocking_gate_count': len(blocking_gates),
        'required_actions': [str(row) for row in _sequence(payload.get('required_actions'))],
        'evidence_refs': evidence_refs,
        'artifact_graph_entry_count': len(_sequence(payload.get('artifact_graph'))),
        'gate_results': gate_results,
        'gate_result_count': len(gate_results),
        'policy': {
            'bounded': True,
            'contains_full_transcript': False,
            'executes_providers': False,
            'executes_mutations': False,
            'mutates_branches': False,
            'performs_rollback': False,
        },
    }


def _proof_gate_row(value: object) -> Dict[str, object]:
    row = _mapping(value)
    result: Dict[str, object] = {
        'gate_id': str(row.get('gate_id') or ''),
        'status': str(row.get('status') or 'unknown'),
        'failure_class': str(row.get('failure_class') or ''),
        'exit_code': row.get('exit_code'),
        'command': str(row.get('command') or ''),
        'remediation_command': str(row.get('remediation_command') or ''),
    }
    detail = _bounded_detail(
        str(row.get('detail') or ''),
        max_output_lines=_DEFAULT_MAX_OUTPUT_LINES,
    )
    if detail and result.get('status') == 'failed':
        result['detail'] = detail
    return result


def _latest_proof_ref_from_payload(
    proof: Mapping[str, object],
    *,
    proof_path: Path,
    payload: Mapping[str, object],
) -> Mapping[str, object]:
    reason = _proof_staleness_reasons(proof, payload)
    proof_status = str(proof.get('status') or 'invalid')
    if str(proof.get('schema_version') or '') != PROMOTION_READINESS_PROOF_SCHEMA_VERSION:
        status = 'invalid'
        reason = ('schema-mismatch',)
    elif reason:
        status = 'stale'
    elif proof_status in ('passed', 'failed'):
        status = proof_status
    else:
        status = 'invalid'
        reason = ('verdict-missing',)
    fresh = status in ('passed', 'failed')
    return {
        'schema_version': PROMOTION_READINESS_PROOF_SCHEMA_VERSION,
        'proof_ref': PROMOTION_READINESS_PROOF_REF,
        'proof_path': proof_path.as_posix(),
        'stage': str(proof.get('stage') or ''),
        'status': status,
        'fresh': fresh,
        'reason': ','.join(reason) if reason else 'fresh',
        'promotion_ready': bool(proof.get('promotion_ready')) if fresh else False,
        'recorded_at': str(proof.get('recorded_at') or ''),
        'generated_at': str(proof.get('generated_at') or ''),
        'recorded_verdict': proof_status,
        'head': str(_mapping(proof.get('workspace')).get('head') or ''),
        'dirty': bool(_mapping(proof.get('workspace')).get('dirty')),
        'evidence_refs': list(_sequence(proof.get('evidence_refs'))) if fresh else [],
        'blocking_gate_count': _int_token(proof.get('blocking_gate_count')) if fresh else 0,
    }


def _proof_staleness_reasons(
    proof: Mapping[str, object],
    payload: Mapping[str, object],
) -> Tuple[str, ...]:
    reasons: List[str] = []
    proof_workspace = _mapping(proof.get('workspace'))
    payload_workspace = _mapping(payload.get('workspace'))
    for field in ('stage', 'primary_root', 'promotion_root'):
        if str(proof.get(field) or '') != str(payload.get(field) or ''):
            reasons.append('{}-mismatch'.format(field.replace('_', '-')))
    if str(proof_workspace.get('head') or '') != str(payload_workspace.get('head') or ''):
        reasons.append('head-mismatch')
    if bool(proof_workspace.get('dirty')) != bool(payload_workspace.get('dirty')):
        reasons.append('dirty-state-mismatch')
    return tuple(reasons)


def _bounded_detail(value: str, *, max_output_lines: int) -> str:
    lines = [line.strip() for line in str(value or '').splitlines() if line.strip()]
    if not lines:
        return ''
    return '\n'.join(lines[: max(0, int(max_output_lines))])


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
