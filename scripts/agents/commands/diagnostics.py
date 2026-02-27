"""ACP-2 diagnostics commands."""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Dict

from scripts.agents.commands.claims import _claim_task
from scripts.agents.core.board import _sync_board
from scripts.agents.core.claims import _load_claims
from scripts.agents.core.config import _load_score_config
from scripts.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from scripts.agents.core.events import _load_events
from scripts.agents.core.score import _analyze_state
from scripts.agents.core.score import _select_candidate
from scripts.agents.core.state import _build_state
from scripts.agents.core.state import _status_counts
from scripts.agents.core.utils import _fail
from scripts.agents.core.utils import _get_agent_id

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_cmd_doctor',
    '_cmd_focus',
]

# ============================================================================
# Helpers
# ============================================================================


def _cmd_doctor(args) -> int:
    _sync_board()
    tasks, _ = _build_state(_load_events())
    claims = _load_claims()
    counts = _status_counts(tasks)
    analysis = _analyze_state(tasks, claims)
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    if args.json:

        def emit_json(payload: Dict[str, Any]) -> None:
            if json_lines:
                print(json.dumps(payload, ensure_ascii=True, separators=(',', ':')))
            else:
                print(json.dumps(payload, ensure_ascii=True, indent=2))

        payload = {
            'summary': {
                'total': sum(counts.values()),
                'now': counts['now'],
                'next': counts['next'],
                'blocked': counts['blocked'],
                'done': counts['done'],
                'claims': len(claims),
                'stale_claims': len([c for c in claims.values() if c.get('stale')]),
            },
            'warnings': analysis['warnings'],
            'suggestions': analysis['suggestions'],
        }
        emit_json(payload)
        return 0

    print('Summary')
    print('- tasks: {0}'.format(sum(counts.values())))
    print('- now: {0}'.format(counts['now']))
    print('- next: {0}'.format(counts['next']))
    print('- blocked: {0}'.format(counts['blocked']))
    print('- done: {0}'.format(counts['done']))
    print(
        '- claims: {0} (stale: {1})'.format(
            len(claims),
            len([c for c in claims.values() if c.get('stale')]),
        )
    )
    print('Warnings')
    if analysis['warnings']:
        for line in analysis['warnings'][:10]:
            print('- {0}'.format(line))
    else:
        print('- (none)')
    print('Suggestions')
    if analysis['suggestions']:
        for line in analysis['suggestions'][:10]:
            print('- {0}'.format(line))
    else:
        print('- (none)')
    return 0


def _cmd_focus(args) -> int:  # noqa: C901
    tasks, _ = _build_state(_load_events())
    if not tasks:
        print('No tasks available.')
        return 1
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    claims = _load_claims()
    score_config = _load_score_config(args.score_config)
    candidate = _select_candidate(
        tasks,
        claims,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
    )
    if not candidate:
        print('No eligible tasks found.')
        return 1
    overlap = candidate.get('overlap') or []

    def emit_json(payload: Dict[str, Any]) -> None:
        if json_lines:
            print(json.dumps(payload, ensure_ascii=True, separators=(',', ':')))
        else:
            print(json.dumps(payload, ensure_ascii=True, indent=2))

    if args.json:
        payload = dict(candidate)
        payload['claimed'] = False
    else:
        summary = 'score {0}'.format(candidate['score'])
        if overlap:
            preview = ', '.join(overlap[:OVERLAP_PREVIEW_LIMIT])
            if len(overlap) > OVERLAP_PREVIEW_LIMIT:
                preview = '{0}, ...'.format(preview)
            summary = '{0}; overlap: {1}'.format(summary, preview)
        print('Recommended: {0} ({1})'.format(candidate['task_id'], summary))
        if args.explain:
            for reason in candidate.get('reasons') or []:
                print('- {0}'.format(reason))
    if not args.claim:
        if args.json:
            emit_json(payload)
        return 0
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if candidate['stale'] and not args.force:
        return _fail('Recommended task has a stale claim. Use --force to take over.')
    result = _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
    if args.json:
        payload['claimed'] = result == 0
        emit_json(payload)
    return result
