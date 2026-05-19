"""Transition mutation preflight projection.

Responsibility: report fail-closed mutation readiness for transition profiles.
Usage: import from mutation preflight CLI and transition run payload projection.
Boundary: readiness projection only; no mutation, rollback, provider execution, persistence, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.transition_packs.explain import TRANSITION_PROFILE_KIND_AUTO
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM,
)
from di_effect_tooling.repo.transition_packs.profile_flow.execution import (
    TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY,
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

TRANSITION_MUTATION_PREFLIGHT_SCHEMA_VERSION = 'di-effect.transition-mutation-preflight.v1'
TRANSITION_MUTATION_PREFLIGHT_SCOPE = 'fail-closed-mutation-readiness'
DEFAULT_MUTATION_PREFLIGHT_EFFECT_LEVEL = 'apply'

_REQUIRED_MUTATION_GATES = (
    'transition-plan',
    'coordination',
    'peer-worktrees',
    'rollback-evidence',
    'proof-refs',
    'evidence-sinks',
    'target-scope',
    'provider-membrane',
)
_READY_STATUSES = ('clear', 'complete', 'current', 'ready', 'safe', 'satisfied')
_BLOCKED_STATUSES = ('attention-required', 'blocked', 'dirty', 'failed', 'missing', 'unsafe')

# ============================================================================
# Public API
# ============================================================================


def build_transition_mutation_preflight_path(
    path: Path,
    *,
    kind: str = TRANSITION_PROFILE_KIND_AUTO,
    pack_id: str = '',
    mode: str = '',
    effect_level: str = DEFAULT_MUTATION_PREFLIGHT_EFFECT_LEVEL,
    filesystem_runtime: bool = False,
) -> Mapping[str, object]:
    """Return mutation readiness for one profile path."""
    plan_payload, _plan = build_transition_plan_result(
        path,
        kind=kind,
        pack_id=pack_id,
        mode=mode,
    )
    runtime_closure = (
        TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM
        if filesystem_runtime
        else TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY
    )
    execution = build_transition_execution_envelope(
        plan_payload,
        effect_level=effect_level,
        runtime_closure=runtime_closure,
    )
    return build_transition_mutation_preflight_payload(
        plan_payload=plan_payload,
        execution=execution,
    )


def build_transition_mutation_preflight_payload(
    *,
    plan_payload: Mapping[str, object],
    execution: Mapping[str, object],
    coordination: object = None,
    peer_worktrees: object = None,
    rollback_gate: object = None,
    proof_gate: object = None,
    evidence_gate: object = None,
    target_scope: object = None,
) -> Mapping[str, object]:
    """Return fail-closed mutation readiness from plan and execution payloads."""
    selected = _mapping(plan_payload.get('selected'))
    membrane = _mapping(execution.get('provider_membrane'))
    readiness_gate = build_transition_mutation_readiness_gate(
        plan_payload=plan_payload,
        execution=execution,
        membrane=membrane,
        coordination=coordination,
        peer_worktrees=peer_worktrees,
        rollback_gate=rollback_gate,
        proof_gate=proof_gate,
        evidence_gate=evidence_gate,
        target_scope=target_scope,
    )
    blockers = _tokens(readiness_gate.get('blockers'))
    return {
        'schema_version': TRANSITION_MUTATION_PREFLIGHT_SCHEMA_VERSION,
        'scope': TRANSITION_MUTATION_PREFLIGHT_SCOPE,
        'status': readiness_gate.get('status') or 'blocked',
        'profile_id': selected.get('profile_id') or '',
        'rail': selected.get('rail') or '',
        'pack_id': selected.get('pack_id') or '',
        'mode': selected.get('mode') or '',
        'effect_level': execution.get('effect_level') or '',
        'runtime_closure': execution.get('runtime_closure') or '',
        'gate_status': readiness_gate.get('status') or 'blocked',
        'promotion_allowed': bool(readiness_gate.get('promotion_allowed')),
        'mutation_supported': bool(membrane.get('mutation_supported')),
        'mutation_executed': False,
        'rollback_supported': bool(membrane.get('rollback_supported')),
        'provider_execution_supported': bool(membrane.get('provider_execution_supported')),
        'provider_persistence_supported': bool(membrane.get('provider_persistence_supported')),
        'required_gates': list(_REQUIRED_MUTATION_GATES),
        'readiness_gate': readiness_gate,
        'gate_summary': _gate_summary(readiness_gate),
        'promotion_contract': _promotion_contract(readiness_gate),
        'blockers': list(blockers),
        'provider_membrane': membrane,
        'execution_diagnostics': _mapping(execution.get('diagnostics')),
        'next_actions': _next_actions(blockers),
    }


def build_transition_mutation_readiness_gate(
    *,
    plan_payload: Mapping[str, object],
    execution: Mapping[str, object],
    membrane: object = None,
    coordination: object = None,
    peer_worktrees: object = None,
    rollback_gate: object = None,
    proof_gate: object = None,
    evidence_gate: object = None,
    target_scope: object = None,
) -> Mapping[str, object]:
    """Return one explicit fail-closed mutation promotion gate projection."""
    membrane_payload = _mapping(membrane) or _mapping(execution.get('provider_membrane'))
    gate_rows = (
        _transition_plan_gate(plan_payload=plan_payload, execution=execution),
        _coordination_gate(coordination),
        _peer_worktree_gate(peer_worktrees),
        _rollback_gate(rollback_gate),
        _proof_gate(plan_payload=plan_payload, proof_gate=proof_gate),
        _evidence_gate(plan_payload=plan_payload, evidence_gate=evidence_gate),
        _target_scope_gate(target_scope),
        _provider_membrane_gate(membrane_payload),
    )
    blockers = _dedupe(
        blocker for gate in gate_rows for blocker in _tokens(_mapping(gate).get('blockers'))
    )
    return {
        'schema_version': 'di-effect.transition-mutation-readiness-gate.v1',
        'scope': 'mutation-promotion-preflight',
        'status': 'blocked' if blockers else 'ready',
        'promotion_allowed': not blockers,
        'mutation_executed': False,
        'gates': list(gate_rows),
        'blockers': list(blockers),
    }


def transition_mutation_preflight_summary_lines(
    payload: Mapping[str, object],
) -> Tuple[str, ...]:
    """Return compact human-readable mutation preflight lines."""
    blockers = _tokens(payload.get('blockers'))
    lines = [
        'schema: {}'.format(
            payload.get('schema_version') or TRANSITION_MUTATION_PREFLIGHT_SCHEMA_VERSION
        ),
        'scope: {}'.format(payload.get('scope') or TRANSITION_MUTATION_PREFLIGHT_SCOPE),
        'status: {}'.format(payload.get('status') or 'blocked'),
        'profile: {} rail={} pack={} mode={}'.format(
            payload.get('profile_id') or 'profile.default',
            payload.get('rail') or '-',
            payload.get('pack_id') or '-',
            payload.get('mode') or 'observe',
        ),
        'effect: {} closure={}'.format(
            payload.get('effect_level') or '',
            payload.get('runtime_closure') or '',
        ),
        'gate: {} promotion_allowed={}'.format(
            payload.get('gate_status') or payload.get('status') or 'blocked',
            str(bool(payload.get('promotion_allowed'))).lower(),
        ),
        'mutation: supported={} executed={}'.format(
            bool(payload.get('mutation_supported')),
            bool(payload.get('mutation_executed')),
        ),
        'provider: execution={} persistence={}'.format(
            bool(payload.get('provider_execution_supported')),
            bool(payload.get('provider_persistence_supported')),
        ),
        'rollback: supported={}'.format(bool(payload.get('rollback_supported'))),
        'blockers: {}'.format('; '.join(blockers) if blockers else '-'),
    ]
    return tuple(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _transition_plan_gate(
    *,
    plan_payload: Mapping[str, object],
    execution: Mapping[str, object],
) -> Mapping[str, object]:
    blockers = []
    if not _mapping(plan_payload.get('plan')):
        blockers.append('transition plan is unavailable')
    for reason in _tokens(_mapping(execution.get('diagnostics')).get('blocked_reasons')):
        blockers.append(reason)
    return _gate_payload('transition-plan', _status_from_blockers(blockers), blockers)


def _coordination_gate(value: object) -> Mapping[str, object]:
    payload = _mapping(value)
    if not payload:
        return _gate_payload('coordination', 'blocked', ('coordination gate evidence missing',))
    blockers = []
    status = _text(payload.get('status') or payload.get('state'))
    attention_state = _text(payload.get('attention_state') or payload.get('attention'))
    if bool(payload.get('dirty')):
        blockers.append('current worktree dirty')
    if bool(payload.get('blocked')):
        blockers.append('coordination state blocked')
    if attention_state and attention_state != 'clear':
        reason = _text(payload.get('attention_reason') or payload.get('reason'))
        blockers.append('coordination attention required{}'.format(f': {reason}' if reason else ''))
    elif status and status not in _READY_STATUSES:
        blockers.append('coordination state not safe{}'.format(f': {status}' if status else ''))
    if status in _BLOCKED_STATUSES:
        blockers.append('coordination state not safe: {}'.format(status))
    return _gate_payload('coordination', _status_from_blockers(blockers), blockers)


def _peer_worktree_gate(value: object) -> Mapping[str, object]:
    if value is None:
        return _gate_payload(
            'peer-worktrees',
            'blocked',
            ('peer worktree cleanliness evidence missing',),
        )
    payload = _mapping(value)
    if payload and bool(payload.get('all_clean')):
        return _gate_payload('peer-worktrees', 'ready', ())
    rows = _peer_rows(value)
    blockers = []
    for row in rows:
        if _peer_dirty(row):
            blockers.append('dirty peer worktree: {}'.format(_peer_label(row)))
    return _gate_payload('peer-worktrees', _status_from_blockers(blockers), blockers)


def _rollback_gate(value: object) -> Mapping[str, object]:
    payload = _mapping(value)
    if not payload:
        return _gate_payload('rollback-evidence', 'blocked', ('rollback evidence gate missing',))
    refs = _refs_from_gate(payload, keys=('rollback_refs', 'evidence_refs', 'refs'))
    blockers = []
    if not _gate_ready(payload):
        blockers.append('rollback evidence gate not ready')
    if not refs:
        blockers.append('rollback evidence refs missing')
    return _gate_payload('rollback-evidence', _status_from_blockers(blockers), blockers, refs=refs)


def _proof_gate(
    *,
    plan_payload: Mapping[str, object],
    proof_gate: object,
) -> Mapping[str, object]:
    payload = _mapping(proof_gate)
    refs = _merge_tokens(
        _refs_from_gate(payload, keys=('proof_refs', 'proof_set_ids', 'refs')),
        _proof_refs_from_plan(plan_payload),
    )
    blockers = []
    if payload and not _gate_ready(payload):
        blockers.append('proof gate not ready')
    if not refs:
        blockers.append('proof refs missing')
    return _gate_payload('proof-refs', _status_from_blockers(blockers), blockers, refs=refs)


def _evidence_gate(
    *,
    plan_payload: Mapping[str, object],
    evidence_gate: object,
) -> Mapping[str, object]:
    payload = _mapping(evidence_gate)
    refs = _merge_tokens(
        _refs_from_gate(payload, keys=('evidence_sink_refs', 'evidence_refs', 'refs')),
        _evidence_refs_from_plan(plan_payload),
    )
    blockers = []
    if payload and not _gate_ready(payload):
        blockers.append('evidence gate not ready')
    if not refs:
        blockers.append('evidence sink refs missing')
    return _gate_payload('evidence-sinks', _status_from_blockers(blockers), blockers, refs=refs)


def _target_scope_gate(value: object) -> Mapping[str, object]:
    payload = _mapping(value)
    if not payload:
        return _gate_payload('target-scope', 'blocked', ('target scope gate missing',))
    scope_id = _display_text(payload.get('scope_id') or payload.get('id') or payload.get('scope'))
    allowed = bool(payload.get('allowed'))
    blockers = []
    if not allowed:
        blockers.append('target scope disallowed{}'.format(f': {scope_id}' if scope_id else ''))
    return _gate_payload(
        'target-scope',
        _status_from_blockers(blockers),
        blockers,
        refs=(scope_id,),
    )


def _provider_membrane_gate(membrane: Mapping[str, object]) -> Mapping[str, object]:
    blockers = []
    if not membrane.get('mutation_supported'):
        blockers.append('mutation unsupported by selected provider membrane')
    if not membrane.get('rollback_supported'):
        blockers.append('rollback unsupported by selected provider membrane')
    if not membrane.get('provider_execution_supported'):
        blockers.append('provider execution unsupported by selected provider membrane')
    if not membrane.get('provider_persistence_supported'):
        blockers.append('provider persistence unsupported by selected provider membrane')
    return _gate_payload('provider-membrane', _status_from_blockers(blockers), blockers)


def _gate_summary(readiness_gate: Mapping[str, object]) -> Mapping[str, object]:
    gates = tuple(_mapping(row) for row in _tokens_or_rows(readiness_gate.get('gates')))
    ready = tuple(row for row in gates if bool(row.get('ready')))
    blocked = tuple(row for row in gates if not bool(row.get('ready')))
    refs = _dedupe(ref for row in gates for ref in _tokens(row.get('refs')))
    blockers = _dedupe(blocker for row in gates for blocker in _tokens(row.get('blockers')))
    return {
        'schema_version': 'di-effect.transition-mutation-gate-summary.v1',
        'gate_count': len(gates),
        'ready_gate_count': len(ready),
        'blocked_gate_count': len(blocked),
        'ready_gate_ids': [str(row.get('gate_id') or '') for row in ready],
        'blocked_gate_ids': [str(row.get('gate_id') or '') for row in blocked],
        'evidence_refs': list(refs),
        'blocker_refs': list(blockers),
        'promotion_allowed': bool(readiness_gate.get('promotion_allowed')),
    }


def _promotion_contract(readiness_gate: Mapping[str, object]) -> Mapping[str, object]:
    """Return the explicit current-LTS contract for mutation promotion preflight."""
    summary = _gate_summary(readiness_gate)
    return {
        'schema_version': 'di-effect.transition-mutation-promotion-contract.v1',
        'scope': 'mutation-promotion-readiness-contract',
        'status': readiness_gate.get('status') or 'blocked',
        'fail_closed': True,
        'promotion_allowed': bool(readiness_gate.get('promotion_allowed')),
        'mutation_execution_current_lts': False,
        'pilot_mode': 'synthetic-preflight-only',
        'required_gates': list(_REQUIRED_MUTATION_GATES),
        'ready_gate_ids': list(_tokens(summary.get('ready_gate_ids'))),
        'blocked_gate_ids': list(_tokens(summary.get('blocked_gate_ids'))),
        'evidence_refs': list(_tokens(summary.get('evidence_refs'))),
        'blocker_refs': list(_tokens(summary.get('blocker_refs'))),
        'policy': {
            'read_only': True,
            'executes_mutation': False,
            'executes_rollback': False,
            'executes_provider': False,
            'persists_provider_state': False,
        },
    }


def _gate_payload(
    gate_id: str,
    status: str,
    blockers: object,
    *,
    refs: object = None,
) -> Mapping[str, object]:
    return {
        'gate_id': gate_id,
        'status': status,
        'ready': status == 'ready',
        'refs': list(_tokens(refs)),
        'blockers': list(_tokens(blockers)),
    }


def _status_from_blockers(blockers: object) -> str:
    return 'blocked' if _tokens(blockers) else 'ready'


def _peer_rows(value: object) -> Tuple[Mapping[str, object], ...]:
    payload = _mapping(value)
    if payload:
        worktrees = payload.get('worktrees') or payload.get('peers')
        if isinstance(worktrees, (list, tuple)):
            return tuple(_mapping(row) for row in worktrees)
        return (payload,)
    if isinstance(value, (list, tuple)):
        return tuple(_mapping(row) for row in value)
    return ()


def _peer_dirty(row: Mapping[str, object]) -> bool:
    status = _text(row.get('status') or row.get('state'))
    return bool(row.get('dirty')) or status == 'dirty'


def _peer_label(row: Mapping[str, object]) -> str:
    return (
        _display_text(row.get('path'))
        or _display_text(row.get('worktree'))
        or _display_text(row.get('branch'))
        or 'peer'
    )


def _gate_ready(payload: Mapping[str, object]) -> bool:
    if bool(payload.get('ready')):
        return True
    status = _text(payload.get('status') or payload.get('state'))
    return status in _READY_STATUSES


def _refs_from_gate(payload: Mapping[str, object], *, keys: Tuple[str, ...]) -> Tuple[str, ...]:
    rows = []
    for key in keys:
        rows.extend(_tokens(payload.get(key)))
    return _dedupe(rows)


def _proof_refs_from_plan(plan_payload: Mapping[str, object]) -> Tuple[str, ...]:
    return _merge_tokens(
        _mapping(plan_payload.get('plan')).get('proof_set_ids'),
        _mapping(plan_payload.get('profile')).get('proof_set_ids'),
    )


def _evidence_refs_from_plan(plan_payload: Mapping[str, object]) -> Tuple[str, ...]:
    return _merge_tokens(
        _mapping(plan_payload.get('selected')).get('evidence_sink_refs'),
        _mapping(plan_payload.get('profile')).get('evidence_sink_refs'),
    )


def _next_actions(blockers: Tuple[str, ...]) -> Tuple[str, ...]:
    if not blockers:
        return ()
    return (
        'use observe or advise mode for current Gate A transition work',
        'open a governed change for mutation, rollback, provider persistence, and proof gates',
    )


def _dedupe(values: object) -> Tuple[str, ...]:
    rows = []
    seen = set()
    for value in _tokens(values):
        if value in seen:
            continue
        seen.add(value)
        rows.append(value)
    return tuple(rows)


def _merge_tokens(*rows: object) -> Tuple[str, ...]:
    return _dedupe(token for row in rows for token in _tokens(row))


def _tokens(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, Iterable) and not isinstance(value, (Mapping, str, bytes)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)


def _tokens_or_rows(value: object) -> Tuple[object, ...]:
    if isinstance(value, (list, tuple)):
        return tuple(value)
    return ()


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _text(value: object) -> str:
    return str(value or '').strip().lower()


def _display_text(value: object) -> str:
    return str(value or '').strip()
