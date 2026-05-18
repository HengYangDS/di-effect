"""Transition advice read surfaces.

Responsibility: project bounded local advice artifacts into a compact next-action card.
Usage: import from transition workcell CLI and focused tests.
Boundary: read-only projection from existing advice refs; no provider execution, provider
persistence, mutation, rollback, block mode, or auto mode.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_ADVICE_CARD_SCHEMA_VERSION = 'di-effect.transition-advice-card.v1'
TRANSITION_ADVICE_CARD_SCOPE = 'transition-advice-card'
DEFAULT_MAX_ADVICE_ROWS = 4

# ============================================================================
# Public API
# ============================================================================


def transition_advice_card(
    payload: Mapping[str, object],
    *,
    max_rows: int = DEFAULT_MAX_ADVICE_ROWS,
) -> Mapping[str, object]:
    """Return a bounded actionable advice card for one transition run payload."""
    workcell = _mapping(payload.get('transition_workcell'))
    selected = _mapping(payload.get('selected'))
    run = _mapping(payload.get('run'))
    advice_refs = _advice_refs(payload)
    rows, unreadable_refs, omitted_rows = _advice_rows(
        payload,
        advice_refs=advice_refs,
        max_rows=max_rows,
    )
    next_action = _next_action(_primary_row(rows), has_rows=bool(rows))
    return {
        'schema_version': TRANSITION_ADVICE_CARD_SCHEMA_VERSION,
        'scope': TRANSITION_ADVICE_CARD_SCOPE,
        'status': _card_status(advice_refs=advice_refs, rows=rows, unreadable_refs=unreadable_refs),
        'rail': workcell.get('rail') or selected.get('rail') or '',
        'pack_id': workcell.get('pack_id') or selected.get('pack_id') or '',
        'profile_id': workcell.get('profile_id') or selected.get('profile_id') or '',
        'run_id': workcell.get('run_id') or run.get('run_id') or '',
        'advice_refs': list(advice_refs),
        'advice_ref_count': len(advice_refs),
        'unreadable_advice_refs': list(unreadable_refs),
        'action_row_count': len(rows),
        'omitted_action_rows': omitted_rows,
        'next_action': next_action,
        'rows': list(rows),
    }


def transition_advice_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable summary lines for one transition advice card."""
    card = transition_advice_card(payload)
    next_action = _mapping(card.get('next_action'))
    return (
        'schema: {}'.format(card.get('schema_version') or TRANSITION_ADVICE_CARD_SCHEMA_VERSION),
        'scope: {}'.format(card.get('scope') or TRANSITION_ADVICE_CARD_SCOPE),
        'status: {}'.format(card.get('status') or 'empty'),
        'profile: {} rail={} pack={}'.format(
            card.get('profile_id') or '-',
            card.get('rail') or '-',
            card.get('pack_id') or '-',
        ),
        'advice_refs: {} unreadable={}'.format(
            card.get('advice_ref_count') or 0,
            len(_sequence(card.get('unreadable_advice_refs'))),
        ),
        'action_rows: {} omitted={}'.format(
            card.get('action_row_count') or 0,
            card.get('omitted_action_rows') or 0,
        ),
        'next_action: {}'.format(next_action.get('summary') or '-'),
        'next_command: {}'.format(next_action.get('next_command') or '-'),
        'evidence_anchor: {}'.format(next_action.get('evidence_anchor') or '-'),
        'human_confirmation: {}'.format(str(bool(next_action.get('requires_human'))).lower()),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _advice_rows(
    payload: Mapping[str, object],
    *,
    advice_refs: Tuple[str, ...],
    max_rows: int,
) -> Tuple[Tuple[Mapping[str, object], ...], Tuple[Mapping[str, object], ...], int]:
    rows = []
    unreadable_refs = []
    omitted_rows = 0
    limit = max(0, max_rows)
    for advice_ref in advice_refs:
        try:
            advice_payload = load_json_mapping(_resolve_advice_ref(payload, advice_ref))
        except (OSError, TypeError, ValueError) as exc:
            unreadable_refs.append({'ref': advice_ref, 'error': str(exc)})
            continue
        for index, row in enumerate(_recommendation_rows(advice_payload)):
            if len(rows) >= limit:
                omitted_rows += 1
                continue
            rows.append(_row_card(advice_ref=advice_ref, index=index, row=row))
    return tuple(rows), tuple(unreadable_refs), omitted_rows


def _advice_refs(payload: Mapping[str, object]) -> Tuple[str, ...]:
    workcell = _mapping(payload.get('transition_workcell'))
    capsule = _mapping(payload.get('transition_context_capsule'))
    return _tokens(workcell.get('advice_refs') or capsule.get('advice_refs'))


def _recommendation_rows(payload: Mapping[str, object]) -> Tuple[Mapping[str, object], ...]:
    values = payload.get('recommendations')
    if not isinstance(values, (list, tuple)):
        return ()
    rows = []
    for value in values:
        if isinstance(value, Mapping):
            rows.append(cast(Mapping[str, object], value))
    return tuple(rows)


def _row_card(
    *,
    advice_ref: str,
    index: int,
    row: Mapping[str, object],
) -> Mapping[str, object]:
    evidence_refs = _tokens(row.get('evidence_refs')) or (advice_ref,)
    evidence_anchor = _text(row.get('evidence_anchor')) or evidence_refs[0]
    return {
        'advice_ref': advice_ref,
        'index': index,
        'finding_id': _text(row.get('finding_id')),
        'finding': _text(row.get('finding')),
        'action': _text(row.get('action')),
        'recommended_action': _text(row.get('recommended_action')),
        'reason': _text(row.get('reason')),
        'risk': _text(row.get('risk')),
        'risk_level': _text(row.get('risk_level')),
        'confidence': _text(row.get('confidence')),
        'next_command': _text(row.get('next_command')),
        'evidence_anchor': evidence_anchor,
        'evidence_refs': list(evidence_refs),
        'requires_human_confirmation': bool(row.get('requires_human_confirmation', True)),
        'unsupported_actions': list(_tokens(row.get('unsupported_actions'))),
    }


def _primary_row(rows: Tuple[Mapping[str, object], ...]) -> Mapping[str, object]:
    for row in rows:
        if row.get('action') == 'replay-local-proof-command':
            return row
    for row in rows:
        if row.get('next_command'):
            return row
    if rows:
        return rows[0]
    return {}


def _next_action(row: Mapping[str, object], *, has_rows: bool) -> Mapping[str, object]:
    if not row:
        return {
            'kind': 'inspect-advice-refs' if has_rows else 'inspect-transition-workcell',
            'summary': 'No readable advice recommendation rows are available.',
            'next_command': '',
            'evidence_anchor': '',
            'requires_human': True,
            'autocontinue_allowed': False,
        }
    requires_human = bool(row.get('requires_human_confirmation', True))
    next_command = _text(row.get('next_command'))
    return {
        'kind': row.get('action') or 'review-advice',
        'summary': row.get('recommended_action') or row.get('finding') or 'Review advice rows.',
        'next_command': next_command,
        'evidence_anchor': row.get('evidence_anchor') or '',
        'requires_human': requires_human,
        'autocontinue_allowed': bool(next_command) and not requires_human,
        'risk': row.get('risk') or '',
        'risk_level': row.get('risk_level') or '',
        'confidence': row.get('confidence') or '',
    }


def _card_status(
    *,
    advice_refs: Tuple[str, ...],
    rows: Tuple[Mapping[str, object], ...],
    unreadable_refs: Tuple[Mapping[str, object], ...],
) -> str:
    if rows:
        return 'ready'
    if not advice_refs:
        return 'missing-advice-refs'
    if unreadable_refs:
        return 'unreadable'
    return 'empty'


def _resolve_advice_ref(payload: Mapping[str, object], advice_ref: str) -> Path:
    path = Path(advice_ref)
    if path.is_absolute():
        return path
    root = _text(_mapping(payload.get('local_runtime')).get('root'))
    if root:
        return Path(root) / path
    return path


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _tokens(value: object) -> Tuple[str, ...]:
    if value in (None, ''):
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(_text(item) for item in value if _text(item))
    token = _text(value)
    if not token:
        return ()
    return (token,)


def _sequence(value: object) -> Tuple[object, ...]:
    if isinstance(value, (list, tuple)):
        return tuple(value)
    return ()


def _text(value: object) -> str:
    return str(value or '').strip()
