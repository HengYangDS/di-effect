"""Control-plane diagnostics commands.

Responsibility: Produce diagnostic summaries and focus recommendations for control-plane.
Usage: Call run_doctor() or run_focus() from CLI wiring.
Boundary: Reads control-plane state and emits summaries without mutating tasks.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Dict
from typing import List

from di_effect_cli.agents.commands.claims import run_claim
from di_effect_cli.agents.core.config import load_score_config
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.io.output import emit_json
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.projection import build_state_projection
from di_effect_cli.agents.state.projection import state_projection_counts
from di_effect_cli.agents.state.projection import state_projection_warnings
from di_effect_cli.agents.state.score import StateAnalysis
from di_effect_cli.agents.state.score import analyze_state
from di_effect_cli.agents.state.score import select_candidate
from di_effect_cli.agents.state.tasks import build_state
from di_effect_cli.agents.state.tasks import status_counts
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section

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
    """Emit control-plane diagnostic summary output.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    sync_board()
    events = load_events()
    tasks, _ = build_state(events)
    claims = load_claims()
    counts = status_counts(tasks)
    projection = build_state_projection(tasks, claims, events)
    projection_counts = state_projection_counts(projection)
    analysis = analyze_state(tasks, claims)
    warnings = _dedupe_lines(analysis['warnings'] + state_projection_warnings(tasks, projection))
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    if args.json:
        payload = {
            'summary': {
                'total': sum(counts.values()),
                'now': counts['now'],
                'next': counts['next'],
                'blocked': counts['blocked'],
                'done': counts['done'],
                'claims': len(claims),
                'stale_claims': len([c for c in claims.values() if c.get('stale')]),
                'state_projection': projection_counts,
            },
            'warnings': warnings,
            'suggestions': analysis['suggestions'],
        }
        emit_json(payload, json_lines=json_lines)
        return 0

    emit_report(_render_doctor_report(counts, claims, projection_counts, warnings, analysis))
    return 0


def run_focus(args: SimpleNamespace) -> int:  # noqa: C901, PLR0912
    """Recommend the next control-plane task and optionally claim it.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    events = load_events()
    tasks, _ = build_state(events)
    if not tasks:
        emit_report(
            render_report(
                'Recommended Task',
                [render_section('Result', body=['No tasks available.'])],
            )
        )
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
        emit_report(
            render_report(
                'Recommended Task',
                [render_section('Result', body=['No eligible tasks found.'])],
            )
        )
        return 1
    overlap = candidate.get('overlap') or []

    if args.json:
        projection = build_state_projection(tasks, claims, events)
        task_projection = projection.get(candidate['task_id']) or {}
        payload = dict(candidate)
        payload['claimed'] = False
        payload['state_projection'] = {
            'task': task_projection,
            'summary': state_projection_counts(projection),
        }
    else:
        summary = 'score {0}'.format(candidate['score'])
        blocked_overlap = candidate.get('blocked_overlap') or []
        shared_overlap = candidate.get('shared_overlap') or []
        if blocked_overlap:
            preview = ', '.join(blocked_overlap[:OVERLAP_PREVIEW_LIMIT])
            if len(blocked_overlap) > OVERLAP_PREVIEW_LIMIT:
                preview = '{0}, ...'.format(preview)
            summary = '{0}; overlap: {1}'.format(summary, preview)
        elif shared_overlap:
            preview = ', '.join(shared_overlap[:OVERLAP_PREVIEW_LIMIT])
            if len(shared_overlap) > OVERLAP_PREVIEW_LIMIT:
                preview = '{0}, ...'.format(preview)
            summary = '{0}; shared overlap: {1}'.format(summary, preview)
        elif overlap:
            preview = ', '.join(overlap[:OVERLAP_PREVIEW_LIMIT])
            if len(overlap) > OVERLAP_PREVIEW_LIMIT:
                preview = '{0}, ...'.format(preview)
            summary = '{0}; overlap: {1}'.format(summary, preview)
        emit_report(_render_focus_report(candidate, summary=summary, explain=bool(args.explain)))
    if not args.claim:
        if args.json:
            emit_json(payload, json_lines=json_lines)
        return 0
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    if candidate['stale'] and not args.force:
        return fail('Recommended task has a stale claim. Use --force to take over.')
    result = run_claim(
        SimpleNamespace(
            task_id=candidate['task_id'],
            ttl_min=args.ttl_min,
            force=args.force,
            agent=agent_id,
            sync_files=False,
            bootstrap_worktree=True,
        )
    )
    if args.json:
        payload['claimed'] = result == 0
        emit_json(payload, json_lines=json_lines)
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _dedupe_lines(lines: List[str]) -> List[str]:
    unique: List[str] = []
    seen = set()
    for line in lines:
        text = str(line)
        if text in seen:
            continue
        unique.append(text)
        seen.add(text)
    return unique


def _render_doctor_report(
    counts: Dict[str, int],
    claims: Dict[str, Dict[str, object]],
    projection_counts: Dict[str, int],
    warnings: List[str],
    analysis: StateAnalysis,
) -> str:
    return render_report(
        'Control Plane Diagnostics',
        [
            render_section(
                'Summary',
                rows=[
                    ('Tasks', sum(counts.values())),
                    ('Now', counts['now']),
                    ('Next', counts['next']),
                    ('Blocked', counts['blocked']),
                    ('Done', counts['done']),
                    ('Claims', len(claims)),
                    ('Stale claims', len([c for c in claims.values() if c.get('stale')])),
                    (
                        'Projection',
                        ', '.join(
                            [
                                '{0}={1}'.format(name, projection_counts[name])
                                for name in projection_counts
                            ]
                        ),
                    ),
                ],
            ),
            render_section('Warnings', bullets=warnings[:10] or ['(none)']),
            render_section(
                'Suggestions',
                bullets=analysis['suggestions'][:10] or ['(none)'],
            ),
        ],
    )


def _render_focus_report(candidate: Dict[str, object], *, summary: str, explain: bool) -> str:
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Recommended', candidate.get('task_id')),
                ('Summary', summary),
            ],
        )
    ]
    if explain:
        reasons_value = candidate.get('reasons')
        reasons = [str(item) for item in reasons_value] if isinstance(reasons_value, list) else []
        sections.append(
            render_section(
                'Reasons',
                bullets=reasons or ['(none)'],
            )
        )
    return render_report('Recommended Task', sections)
