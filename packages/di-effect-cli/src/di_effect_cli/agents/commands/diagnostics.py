"""ACP-2 diagnostics commands.

Responsibility: Produce diagnostic summaries and focus recommendations for ACP-2.
Usage: Call run_doctor() or run_focus() from CLI wiring.
Boundary: Reads ACP-2 state and emits summaries without mutating tasks.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace
from typing import Any
from typing import Dict

from di_effect_cli.agents.commands.claims import claim_task
from di_effect_cli.agents.core.board import sync_board
from di_effect_cli.agents.core.claims import load_claims
from di_effect_cli.agents.core.config import load_score_config
from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.core.events import load_events
from di_effect_cli.agents.core.score import analyze_state
from di_effect_cli.agents.core.score import select_candidate
from di_effect_cli.agents.core.state import build_state
from di_effect_cli.agents.core.state import status_counts
from di_effect_cli.agents.core.utils import fail
from di_effect_cli.agents.core.utils import get_agent_id

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_doctor',
    'run_focus',
]

# ============================================================================
# Public API
# ============================================================================


def run_doctor(args: SimpleNamespace) -> int:
    """Emit ACP-2 diagnostic summary output.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    sync_board()
    tasks, _ = build_state(load_events())
    claims = load_claims()
    counts = status_counts(tasks)
    analysis = analyze_state(tasks, claims)
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    if args.json:

        def emit_json(payload: Dict[str, Any]) -> None:
            """Emit JSON payloads honoring json/json_lines modes.

            Args:
                payload (Dict[str, Any]): Payload to emit.
            """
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


def run_focus(args: SimpleNamespace) -> int:  # noqa: C901
    """Recommend the next ACP-2 task and optionally claim it.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    tasks, _ = build_state(load_events())
    if not tasks:
        print('No tasks available.')
        return 1
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    claims = load_claims()
    score_config = load_score_config(args.score_config)
    candidate = select_candidate(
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
        """Emit JSON payloads honoring json/json_lines modes.

        Args:
            payload (Dict[str, Any]): Payload to emit.
        """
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
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if candidate['stale'] and not args.force:
        return fail('Recommended task has a stale claim. Use --force to take over.')
    result = claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
    if args.json:
        payload['claimed'] = result == 0
        emit_json(payload)
    return result
