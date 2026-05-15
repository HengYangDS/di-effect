"""Transition execution envelope projection.

Responsibility: define the controlled transaction boundary for transition runs.
Usage: import from transition run projection before constructing run/outcome records.
Boundary: pure envelope construction only; no proof execution, provider execution, IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_EXECUTION_ENVELOPE_SCHEMA_VERSION = 'di-effect.transition-execution-envelope.v1'
TRANSITION_EXECUTION_LEVELS = ('dry-run', 'advise', 'apply')
DEFAULT_TRANSITION_EFFECT_LEVEL = 'dry-run'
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
        message = 'unsupported transition effect level: {}'.format(level)
        raise ValueError(message)
    return level


def build_transition_execution_envelope(
    plan_payload: Mapping[str, object],
    *,
    effect_level: str = '',
) -> Mapping[str, object]:
    """Return one fail-closed execution transaction envelope for a plan payload."""
    selected = _mapping(plan_payload.get('selected'))
    plan = _mapping(plan_payload.get('plan'))
    pack = _mapping(plan_payload.get('pack'))
    selected_level = normalize_transition_effect_level(effect_level)
    supported_levels = _supported_effect_levels(pack)
    blocked_reasons = list(_blocked_reasons(plan, pack, selected_level, supported_levels))
    status = 'blocked' if blocked_reasons else 'succeeded'
    return {
        'schema_version': TRANSITION_EXECUTION_ENVELOPE_SCHEMA_VERSION,
        'scope': 'controlled-transaction-boundary',
        'effect_level': selected_level,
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
                blocked=bool(blocked_reasons),
            ),
        },
        'side_effects': _side_effects(effect_level=selected_level, blocked=bool(blocked_reasons)),
        'diagnostics': {
            'blocked_reasons': blocked_reasons,
            'message': _diagnostic_message(blocked_reasons, selected_level),
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _supported_effect_levels(pack: Mapping[str, object]) -> Tuple[str, ...]:
    levels = _tokens(pack.get('effect_levels'))
    if levels:
        return levels
    return ('dry-run', 'advise')


def _blocked_reasons(
    plan: Mapping[str, object],
    pack: Mapping[str, object],
    effect_level: str,
    supported_levels: Tuple[str, ...],
) -> Tuple[str, ...]:
    reasons = []
    if not plan:
        reasons.append('transition plan is unavailable')
    if effect_level not in supported_levels:
        pack_id = str(pack.get('pack_id') or 'selected pack').strip()
        reasons.append('effect level {} is not supported by {}'.format(effect_level, pack_id))
    if effect_level == 'apply' and effect_level in supported_levels:
        unsupported_actions = set(_tokens(pack.get('unsupported_actions')))
        if 'provider_execution' in unsupported_actions:
            reasons.append('provider execution remains unsupported for this pack')
        if 'provider_persistence' in unsupported_actions:
            reasons.append('provider persistence remains unsupported for this pack')
        if 'mutation' in unsupported_actions:
            reasons.append('mutation remains unsupported for this pack')
    return tuple(reasons)


def _transaction_steps(*, effect_level: str, blocked: bool) -> Tuple[Mapping[str, object], ...]:
    if blocked:
        return (
            _step('resolve-plan', 'succeeded'),
            _step('effect-level-gate', 'blocked'),
            _step('proof-execution', 'blocked'),
            _step('evidence-write', 'blocked'),
            _step('chronicle-write', 'blocked'),
            _step('mutation', 'blocked'),
        )
    if effect_level == 'dry-run':
        return (
            _step('resolve-plan', 'succeeded'),
            _step('proof-execution', 'skipped'),
            _step('evidence-write', 'skipped'),
            _step('chronicle-write', 'skipped'),
            _step('mutation', 'skipped'),
        )
    if effect_level == 'advise':
        return (
            _step('resolve-plan', 'succeeded'),
            _step('advice-projection', 'succeeded'),
            _step('proof-execution', 'skipped'),
            _step('evidence-write', 'skipped'),
            _step('chronicle-write', 'skipped'),
            _step('mutation', 'skipped'),
        )
    return (
        _step('resolve-plan', 'succeeded'),
        _step('proof-execution', 'pending'),
        _step('evidence-write', 'pending'),
        _step('chronicle-write', 'pending'),
        _step('mutation', 'pending'),
    )


def _side_effects(*, effect_level: str, blocked: bool) -> Mapping[str, object]:
    planned = effect_level == 'apply' and not blocked
    payload = {}
    for field_name in _SIDE_EFFECT_FIELDS:
        payload['will_{}'.format(field_name)] = planned
        payload['did_{}'.format(field_name)] = False
    return payload


def _step(name: str, status: str) -> Mapping[str, object]:
    return {'name': name, 'status': status}


def _transaction_id(plan: Mapping[str, object], effect_level: str) -> str:
    plan_id = str(plan.get('plan_id') or '').strip() or 'plan.transition.unresolved'
    return 'tx.{}.{}'.format(plan_id, effect_level)


def _diagnostic_message(blocked_reasons: Iterable[str], effect_level: str) -> str:
    reasons = tuple(blocked_reasons)
    if reasons:
        return '; '.join(reasons)
    if effect_level == 'dry-run':
        return 'dry-run transaction completed without runtime side effects'
    if effect_level == 'advise':
        return 'advise transaction completed without runtime side effects'
    return 'apply transaction passed the static execution boundary'


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return value
    return {}


def _tokens(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip().lower() for item in value if str(item).strip())
    token = str(value).strip().lower()
    if not token:
        return ()
    return (token,)
