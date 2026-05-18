"""Transition mutation preflight projection.

Responsibility: report fail-closed mutation readiness for transition profiles.
Usage: import from mutation preflight CLI and transition run payload projection.
Boundary: readiness projection only; no mutation, rollback, provider execution, persistence, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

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
    'coordination mutation gate',
    'provider execution membrane',
    'provider persistence membrane',
    'rollback evidence gate',
    'Chronicle mutation proof gate',
)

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
) -> Mapping[str, object]:
    """Return fail-closed mutation readiness from plan and execution payloads."""
    selected = _mapping(plan_payload.get('selected'))
    membrane = _mapping(execution.get('provider_membrane'))
    blockers = _mutation_blockers(plan_payload=plan_payload, execution=execution, membrane=membrane)
    return {
        'schema_version': TRANSITION_MUTATION_PREFLIGHT_SCHEMA_VERSION,
        'scope': TRANSITION_MUTATION_PREFLIGHT_SCOPE,
        'status': 'blocked' if blockers else 'ready',
        'profile_id': selected.get('profile_id') or '',
        'rail': selected.get('rail') or '',
        'pack_id': selected.get('pack_id') or '',
        'mode': selected.get('mode') or '',
        'effect_level': execution.get('effect_level') or '',
        'runtime_closure': execution.get('runtime_closure') or '',
        'mutation_supported': bool(membrane.get('mutation_supported')),
        'mutation_executed': False,
        'rollback_supported': bool(membrane.get('rollback_supported')),
        'provider_execution_supported': bool(membrane.get('provider_execution_supported')),
        'provider_persistence_supported': bool(membrane.get('provider_persistence_supported')),
        'required_gates': list(_REQUIRED_MUTATION_GATES),
        'blockers': list(blockers),
        'provider_membrane': membrane,
        'execution_diagnostics': _mapping(execution.get('diagnostics')),
        'next_actions': _next_actions(blockers),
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


def _mutation_blockers(
    *,
    plan_payload: Mapping[str, object],
    execution: Mapping[str, object],
    membrane: Mapping[str, object],
) -> Tuple[str, ...]:
    blockers = []
    if not _mapping(plan_payload.get('plan')):
        blockers.append('transition plan is unavailable')
    for reason in _tokens(_mapping(execution.get('diagnostics')).get('blocked_reasons')):
        blockers.append(reason)
    if not membrane.get('mutation_supported'):
        blockers.append('mutation unsupported by selected provider membrane')
    if not membrane.get('rollback_supported'):
        blockers.append('rollback unsupported by selected provider membrane')
    if not membrane.get('provider_execution_supported'):
        blockers.append('provider execution unsupported by selected provider membrane')
    if not membrane.get('provider_persistence_supported'):
        blockers.append('provider persistence unsupported by selected provider membrane')
    blockers.extend(_REQUIRED_MUTATION_GATES)
    return _dedupe(blockers)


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


def _tokens(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip() for item in value if str(item).strip())
    token = str(value).strip()
    if not token:
        return ()
    return (token,)


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}
