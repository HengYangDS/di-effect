"""Transition execution envelope projection.

Responsibility: define the controlled transaction boundary for transition runs.
Usage: import from transition run projection before constructing run/outcome records.
Boundary: pure envelope construction only; no proof execution, provider execution, IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from typing import cast

from di_effect_contracts.repo.transitions.runtime.context.providers import (
    build_transition_provider_membrane,
)

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_EXECUTION_ENVELOPE_SCHEMA_VERSION = 'di-effect.transition-execution-envelope.v1'
TRANSITION_EXECUTION_LEVELS = ('dry-run', 'advise', 'apply')
DEFAULT_TRANSITION_EFFECT_LEVEL = 'dry-run'
TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY = 'projection-only'
TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM = 'local-filesystem'
TRANSITION_RUNTIME_CLOSURES = (
    TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY,
    TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM,
)
TRANSITION_LOCAL_FILESYSTEM_EFFECT_LEVELS = ('advise', 'apply')
_SIDE_EFFECT_FIELDS = (
    'proof',
    'provider',
    'evidence',
    'chronicle',
    'projection',
    'mutation',
)

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_effect_level(value: object) -> str:
    """Return one normalized transition execution effect level."""
    level = str(value or '').strip().lower() or DEFAULT_TRANSITION_EFFECT_LEVEL
    if level not in TRANSITION_EXECUTION_LEVELS:
        message = f'unsupported transition effect level: {level}'
        raise ValueError(message)
    return level


def normalize_transition_runtime_closure(value: object) -> str:
    """Return one normalized transition runtime closure."""
    closure = str(value or '').strip().lower() or TRANSITION_RUNTIME_CLOSURE_PROJECTION_ONLY
    if closure not in TRANSITION_RUNTIME_CLOSURES:
        message = f'unsupported transition runtime closure: {closure}'
        raise ValueError(message)
    return closure


def build_transition_execution_envelope(
    plan_payload: Mapping[str, object],
    *,
    effect_level: str = '',
    runtime_closure: str = '',
) -> Mapping[str, object]:
    """Return one fail-closed execution transaction envelope for a plan payload."""
    selected = _mapping(plan_payload.get('selected'))
    plan = _mapping(plan_payload.get('plan'))
    pack = _mapping(plan_payload.get('pack'))
    selected_level = normalize_transition_effect_level(effect_level)
    selected_closure = normalize_transition_runtime_closure(runtime_closure)
    supported_levels = _supported_effect_levels(pack)
    blocked_reasons = list(
        _blocked_reasons(
            selected,
            plan,
            pack,
            selected_level,
            selected_closure,
            supported_levels,
        )
    )
    status = 'blocked' if blocked_reasons else 'succeeded'
    return {
        'schema_version': TRANSITION_EXECUTION_ENVELOPE_SCHEMA_VERSION,
        'scope': 'controlled-transaction-boundary',
        'effect_level': selected_level,
        'runtime_closure': selected_closure,
        'status': status,
        'profile_id': selected.get('profile_id') or '',
        'pack_id': selected.get('pack_id') or pack.get('pack_id') or '',
        'plan_id': plan.get('plan_id') or '',
        'supported_effect_levels': list(supported_levels),
        'unsupported_effect_levels': [
            level for level in TRANSITION_EXECUTION_LEVELS if level not in supported_levels
        ],
        'transaction': {
            'transaction_id': _transaction_id(plan, selected_level),
            'status': status,
            'commit_required': selected_level == 'apply',
            'steps': _transaction_steps(
                effect_level=selected_level,
                runtime_closure=selected_closure,
                blocked=bool(blocked_reasons),
            ),
        },
        'side_effects': _side_effects(
            effect_level=selected_level,
            runtime_closure=selected_closure,
            blocked=bool(blocked_reasons),
        ),
        'provider_membrane': _provider_membrane(
            pack=pack,
            effect_level=selected_level,
            runtime_closure=selected_closure,
        ),
        'diagnostics': {
            'blocked_reasons': blocked_reasons,
            'message': _diagnostic_message(blocked_reasons, selected_level, selected_closure),
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _supported_effect_levels(pack: Mapping[str, object]) -> tuple[str, ...]:
    levels = _tokens(pack.get('effect_levels'))
    if levels:
        return levels
    return ('dry-run', 'advise')


def _blocked_reasons(
    selected: Mapping[str, object],
    plan: Mapping[str, object],
    pack: Mapping[str, object],
    effect_level: str,
    runtime_closure: str,
    supported_levels: tuple[str, ...],
) -> tuple[str, ...]:
    reasons = []
    if not plan:
        reasons.append('transition plan is unavailable')
    if effect_level not in supported_levels:
        pack_id = str(pack.get('pack_id') or 'selected pack').strip()
        reasons.append(f'effect level {effect_level} is not supported by {pack_id}')
    if effect_level == 'apply' and effect_level in supported_levels:
        if runtime_closure != TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM:
            reasons.append('apply requires explicit local filesystem runtime')
        if runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM and not _tokens(
            selected.get('command_refs')
        ):
            reasons.append('local filesystem apply requires profile command refs')
        unsupported_actions = set(_tokens(pack.get('unsupported_actions')))
        reasons.extend(
            f'{action} remains unsupported for this pack'
            for action in (
                'proof_execution',
                'evidence_write',
                'chronicle_write',
                'projection_write',
            )
            if action in unsupported_actions
        )
    return tuple(reasons)


def _transaction_steps(
    *,
    effect_level: str,
    runtime_closure: str,
    blocked: bool,
) -> tuple[Mapping[str, object], ...]:
    if blocked:
        return (
            _step('resolve-plan', 'succeeded'),
            _step('effect-level-gate', 'blocked'),
            _step('proof-execution', 'blocked'),
            _step('evidence-write', 'blocked'),
            _step('chronicle-write', 'blocked'),
            _step('projection-write', 'blocked'),
            _step('provider-execution', 'blocked'),
            _step('mutation', 'blocked'),
        )
    if effect_level == 'dry-run':
        return (
            _step('resolve-plan', 'succeeded'),
            _step('proof-execution', 'skipped'),
            _step('evidence-write', 'skipped'),
            _step('chronicle-write', 'skipped'),
            _step('projection-write', 'skipped'),
            _step('provider-execution', 'skipped'),
            _step('mutation', 'skipped'),
        )
    if effect_level == 'advise':
        if runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM:
            return (
                _step('resolve-plan', 'succeeded'),
                _step('effect-level-gate', 'succeeded'),
                _step('state-scan', 'pending'),
                _step('advice-projection', 'pending'),
                _step('proof-execution', 'pending'),
                _step('evidence-write', 'pending'),
                _step('chronicle-write', 'pending'),
                _step('projection-write', 'pending'),
                _step('provider-execution', 'skipped'),
                _step('mutation', 'skipped'),
            )
        return (
            _step('resolve-plan', 'succeeded'),
            _step('advice-projection', 'succeeded'),
            _step('proof-execution', 'skipped'),
            _step('evidence-write', 'skipped'),
            _step('chronicle-write', 'skipped'),
            _step('projection-write', 'skipped'),
            _step('provider-execution', 'skipped'),
            _step('mutation', 'skipped'),
        )
    if runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM:
        return (
            _step('resolve-plan', 'succeeded'),
            _step('effect-level-gate', 'succeeded'),
            _step('proof-execution', 'pending'),
            _step('evidence-write', 'pending'),
            _step('chronicle-write', 'pending'),
            _step('projection-write', 'pending'),
            _step('provider-execution', 'skipped'),
            _step('mutation', 'skipped'),
        )
    return (
        _step('resolve-plan', 'succeeded'),
        _step('proof-execution', 'pending'),
        _step('evidence-write', 'pending'),
        _step('chronicle-write', 'pending'),
        _step('projection-write', 'pending'),
        _step('provider-execution', 'pending'),
        _step('mutation', 'pending'),
    )


def _side_effects(
    *,
    effect_level: str,
    runtime_closure: str,
    blocked: bool,
) -> Mapping[str, object]:
    planned = (
        _uses_local_filesystem_runtime(
            effect_level=effect_level,
            runtime_closure=runtime_closure,
        )
        and not blocked
    )
    payload: dict[str, object] = {}
    for field_name in _SIDE_EFFECT_FIELDS:
        payload[f'will_{field_name}'] = _will_side_effect(
            field_name,
            planned=planned,
            runtime_closure=runtime_closure,
        )
        payload[f'did_{field_name}'] = False
    return payload


def _provider_membrane(
    *,
    pack: Mapping[str, object],
    effect_level: str,
    runtime_closure: str,
) -> Mapping[str, object]:
    return build_transition_provider_membrane(
        pack_id=str(pack.get('pack_id') or ''),
        rail=str(pack.get('rail') or ''),
        effect_level=effect_level,
        runtime_closure=runtime_closure,
        unsupported_actions=pack.get('unsupported_actions'),
        boundary_refs=pack.get('entrypoint_refs'),
        metadata={'source': 'transition-execution-envelope'},
    ).to_dict()


def _will_side_effect(
    field_name: str,
    *,
    planned: bool,
    runtime_closure: str,
) -> bool:
    if not planned:
        return False
    if runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM:
        return field_name in ('proof', 'evidence', 'chronicle', 'projection')
    return True


def _uses_local_filesystem_runtime(*, effect_level: str, runtime_closure: str) -> bool:
    return (
        effect_level in TRANSITION_LOCAL_FILESYSTEM_EFFECT_LEVELS
        and runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM
    )


def _step(name: str, status: str) -> Mapping[str, object]:
    return {'name': name, 'status': status}


def _transaction_id(plan: Mapping[str, object], effect_level: str) -> str:
    plan_id = str(plan.get('plan_id') or '').strip() or 'plan.transition.unresolved'
    return f'tx.{plan_id}.{effect_level}'


def _diagnostic_message(
    blocked_reasons: Iterable[str],
    effect_level: str,
    runtime_closure: str,
) -> str:
    reasons = tuple(blocked_reasons)
    if reasons:
        return '; '.join(reasons)
    if effect_level == 'dry-run':
        return 'dry-run transaction completed without runtime side effects'
    if effect_level == 'advise':
        if runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM:
            return 'advise transaction passed the local filesystem observe/advise boundary'
        return 'advise transaction completed without runtime side effects'
    if runtime_closure == TRANSITION_RUNTIME_CLOSURE_LOCAL_FILESYSTEM:
        return 'apply transaction passed the local filesystem execution boundary'
    return 'apply transaction passed the static execution boundary'


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _tokens(value: object) -> tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip().lower() for item in value if str(item).strip())
    token = str(value).strip().lower()
    if not token:
        return ()
    return (token,)
