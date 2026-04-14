"""Control-plane runtime commands.

Responsibility: Run control-plane watch, pulse, and autopilot loops.
Usage: Call runtime handlers from CLI wiring.
Boundary: Operates on control-plane state; does not register CLI commands.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from contextlib import suppress
from datetime import datetime
from datetime import timezone
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.agents.commands.claims import release_task
from di_effect_cli.agents.commands.claims import run_claim
from di_effect_cli.agents.commands.commit.command import run_commit
from di_effect_cli.agents.commands.diagnostics import run_doctor
from di_effect_cli.agents.commands.diagnostics import run_focus
from di_effect_cli.agents.commands.tasks import run_files
from di_effect_cli.agents.core.config import load_git_config
from di_effect_cli.agents.core.config import load_score_config
from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.git.status import git_is_clean
from di_effect_cli.agents.git.status import git_status_entries
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import claims_for_agent
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.claims import touch_claim_file
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.presence import write_agent_heartbeat
from di_effect_cli.agents.state.score import analyze_state
from di_effect_cli.agents.state.score import select_candidate
from di_effect_cli.agents.state.tasks import build_state
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_autopilot',
    'run_pulse',
    'run_watch',
]

# ============================================================================
# Public API
# ============================================================================


def run_pulse(args: SimpleNamespace) -> int:
    """Pulse agent heartbeats and refresh claim timestamps.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    return _pulse_agent(agent_id, silent=args.silent, quiet=False)


def run_watch(args: SimpleNamespace) -> int:  # noqa: C901, PLR0912
    """Run the control-plane watch loop.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    interval = max(1, int(args.interval))
    agent_id = get_agent_id(args)
    quiet = args.quiet or args.daemon
    pulse_enabled = args.pulse
    doctor_enabled = args.doctor
    focus_enabled = args.focus
    board_enabled = args.board
    if args.daemon and not (pulse_enabled or doctor_enabled or focus_enabled or board_enabled):
        pulse_enabled = True
        doctor_enabled = True
    if (args.pulse or args.focus_claim) and not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    cycles = 0
    try:
        while True:
            if pulse_enabled and agent_id:
                _pulse_agent(agent_id, silent=True, quiet=quiet)
            if doctor_enabled:
                if quiet:
                    tasks, _ = build_state(load_events())
                    claims = load_claims()
                    analysis = analyze_state(tasks, claims)
                    warnings = analysis['warnings'][:10]
                    if warnings:
                        _emit_runtime_report('Watch Warnings', bullets=warnings)
                else:
                    run_doctor(SimpleNamespace(json=False))
            if focus_enabled:
                if quiet:
                    tasks, _ = build_state(load_events())
                    claims = load_claims()
                    score_config = load_score_config(args.score_config)
                    candidate = select_candidate(
                        tasks,
                        claims,
                        include_stale=args.include_stale,
                        avoid_overlap=args.avoid_overlap,
                        score_config=score_config,
                    )
                    if candidate and args.focus_claim:
                        if candidate['stale'] and not args.force:
                            return fail(
                                'Recommended task has a stale claim. Use --force to take over.'
                            )
                        if not agent_id:
                            return fail(AGENT_ID_REQUIRED_MESSAGE)
                        run_claim(
                            SimpleNamespace(
                                task_id=candidate['task_id'],
                                ttl_minutes=args.ttl_minutes,
                                force=args.force,
                                agent=agent_id,
                                sync_files=False,
                                bootstrap_worktree=True,
                            )
                        )
                else:
                    focus_args = SimpleNamespace(
                        include_stale=args.include_stale,
                        avoid_overlap=args.avoid_overlap,
                        json=False,
                        explain=False,
                        score_config=args.score_config,
                        claim=args.focus_claim,
                        force=args.force,
                        ttl_minutes=args.ttl_minutes,
                        agent=agent_id,
                    )
                    run_focus(focus_args)
            if board_enabled:
                sync_board()
                board_file = get_paths().board_file
                if board_file.exists() and not quiet:
                    emit_line(read_text(board_file, encoding='utf-8'), stream=sys.stdout)
            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def run_autopilot(args: SimpleNamespace) -> int:  # noqa: C901, PLR0912, PLR0915
    """Run the control-plane autopilot loop.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Status code (0 on success).
    """
    interval = max(1, int(args.interval))
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    checkout_error = _autopilot_checkout_error()
    if checkout_error:
        return fail(checkout_error)
    max_claims = max(1, int(args.max_claims))
    quiet = args.quiet or args.json_lines
    cycles = 0
    try:
        while True:
            tasks, _ = build_state(load_events())
            claims = load_claims()
            agent_claims = claims_for_agent(agent_id, claims)

            if len(agent_claims) < max_claims:
                score_config = load_score_config(args.score_config)
                candidate = select_candidate(
                    tasks,
                    claims,
                    include_stale=args.include_stale,
                    avoid_overlap=args.avoid_overlap,
                    score_config=score_config,
                )
                if candidate:
                    if candidate['stale'] and not args.force:
                        if not quiet:
                            _emit_runtime_report(
                                'Autopilot',
                                rows=[('Task', candidate['task_id'])],
                                body=['Skipped stale claim without --force.'],
                            )
                    else:
                        run_claim(
                            SimpleNamespace(
                                task_id=candidate['task_id'],
                                ttl_minutes=args.ttl_minutes,
                                force=args.force,
                                agent=agent_id,
                                sync_files=False,
                                bootstrap_worktree=False,
                            )
                        )
                elif not quiet:
                    _emit_runtime_report('Autopilot', body=['No eligible tasks found.'])

            _pulse_agent(agent_id, silent=True, quiet=quiet)
            append_event(
                {
                    'type': 'telemetry',
                    'agent': agent_id,
                    'status': 'autopilot_running',
                    'cycle': cycles,
                }
            )

            git_config = load_git_config(args.git_config)
            auto_commit = args.auto_commit
            if auto_commit is None:
                auto_commit = bool(git_config.get('auto_commit'))
            auto_push = args.auto_push
            if auto_push is None:
                auto_push = bool(git_config.get('auto_push'))
            auto_commit_plan = args.auto_commit_plan
            if auto_commit_plan is None:
                auto_commit_plan = bool(git_config.get('auto_commit_plan'))
            if not git_config.get('enabled'):
                auto_commit = False
                auto_commit_plan = False
            if auto_commit_plan:
                auto_commit = False
                quiet = True

            git_entries: List[Dict[str, Any]] = []
            git_files: List[str] = []
            if args.sync_files or args.auto_release_idle or auto_commit or auto_commit_plan:
                git_entries = git_status_entries()
                for entry in git_entries:
                    path = entry.get('path')
                    if path and path not in git_files:
                        git_files.append(path)
            git_clean = git_is_clean(git_entries, allow_untracked=False)

            if args.sync_files and git_files:
                agent_claims = claims_for_agent(agent_id, load_claims())
                if len(agent_claims) == 1:
                    run_files(
                        SimpleNamespace(
                            agent=agent_id,
                            task_id=agent_claims[0]['task_id'],
                            all=False,
                            files='',
                            from_git=True,
                            force=args.force,
                            quiet=True,
                        )
                    )
                elif len(agent_claims) > 1 and not quiet:
                    _emit_runtime_report(
                        'Autopilot',
                        body=['Skipping sync-files with multiple claims.'],
                    )

            if args.auto_release_idle and git_clean:
                current_tasks, _ = build_state(load_events())
                current_claims = load_claims()
                now = datetime.now(timezone.utc)
                for claim in claims_for_agent(agent_id, current_claims):
                    task = current_tasks.get(claim['task_id'])
                    if not task:
                        continue
                    updated = parse_ts(task.get('updated'))
                    if not updated:
                        continue
                    age_min = (now - updated).total_seconds() / 60.0
                    if age_min < args.release_after_min:
                        continue
                    status = task.get('status') or 'next'
                    if args.release_status != 'keep':
                        status = args.release_status
                    release_task(task['id'], agent_id, status)
                    append_event(
                        {
                            'type': 'note',
                            'agent': agent_id,
                            'task_id': task['id'],
                            'message': 'auto-release idle ({0:.0f}m)'.format(age_min),
                        }
                    )
                    if not quiet:
                        _emit_runtime_report(
                            'Autopilot',
                            rows=[
                                ('Task', task['id']),
                                ('Action', 'auto-release idle'),
                                ('Idle minutes', int(age_min)),
                            ],
                        )

            if (auto_commit or auto_commit_plan) and git_files:
                agent_claims = claims_for_agent(agent_id, load_claims())
                if len(agent_claims) == 1:
                    run_commit(
                        SimpleNamespace(
                            agent=agent_id,
                            task_id='',
                            message='',
                            message_template='',
                            git_config=args.git_config,
                            branch_strategy='',
                            branch_prefix='',
                            push=auto_push,
                            remote='',
                            dry_run=False,
                            plan=auto_commit_plan,
                            json=auto_commit_plan or args.json_lines,
                            json_lines=args.json_lines,
                            error_only=False,
                            json_tag=args.json_tag,
                            quiet=quiet,
                            require_enabled=True,
                        )
                    )
                elif len(agent_claims) > 1 and not quiet:
                    _emit_runtime_report(
                        'Autopilot',
                        body=['Skipping auto-commit with multiple claims.'],
                    )

            emit_warnings = not (auto_commit_plan or args.json_lines)
            if quiet:
                current_tasks, _ = build_state(load_events())
                current_claims = load_claims()
                if emit_warnings:
                    analysis = analyze_state(current_tasks, current_claims)
                    warnings = analysis['warnings'][:10]
                    if warnings:
                        _emit_runtime_report('Autopilot Warnings', bullets=warnings)
            elif emit_warnings:
                run_doctor(SimpleNamespace(json=False))

            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _pulse_agent(agent_id: str, *, silent: bool, quiet: bool = False) -> int:
    """Refresh agent heartbeat and claim timestamps.

    Args:
        agent_id (str): Agent id to refresh.
        silent (bool): Skip writing events when True.
        quiet (bool): Suppress status output when True.

    Returns:
        int: Exit code.
    """
    with suppress(OSError):
        write_agent_heartbeat(agent_id)
    claims = load_claims()
    touched: List[str] = []
    for claim in claims.values():
        if claim.get('agent') != agent_id:
            continue
        path = claim['path']
        try:
            touch_claim_file(path)
        except OSError:
            continue
        touched.append(claim['task_id'])
    if not touched:
        if not quiet:
            _emit_runtime_report(
                'Agent Pulse',
                rows=[('Agent', agent_id)],
                body=['No claims found.'],
            )
        return 0
    if not silent:
        append_event(
            {
                'type': 'note',
                'agent': agent_id,
                'message': 'pulse: {0}'.format(', '.join(sorted(touched))),
            }
        )
    sync_board()
    return 0


def _emit_runtime_report(
    title: str,
    *,
    rows: Optional[List[Tuple[str, Any]]] = None,
    bullets: Optional[List[str]] = None,
    body: Optional[List[str]] = None,
) -> None:
    """Emit a human-facing runtime report to stdout.

    Args:
        title (str): Report title.
        rows (Optional[List[Tuple[str, Any]]]): Summary key/value rows.
        bullets (Optional[List[str]]): Detail bullets rendered in the report.
        body (Optional[List[str]]): Detail body lines rendered in the report.
    """
    sections = []
    if rows:
        sections.append(section_payload('Summary', rows=rows))
    if bullets or body:
        sections.append(section_payload('Details', bullets=bullets or [], body=body or []))
    emit_report(
        render_report_payload(title, sections),
        report_type='agent_runtime',
        report_title=title,
        report_sections=sections,
    )


def _autopilot_checkout_error() -> str:
    """Return a fail-fast error when autopilot runs from the primary checkout.

    Returns:
        str: User-facing error message when autopilot must stop, else an empty string.
    """
    root = get_paths().root.resolve()
    try:
        status = evaluate_primary_worktree_branch(root, current_root=root)
    except RuntimeError as exc:
        return str(exc)
    if not status.primary_matches_expected:
        if status.primary_is_dirty:
            return (
                'Primary checkout {0} drifted to {1} and is dirty. Repair the primary worktree '
                'manually before running autopilot.'
            ).format(
                status.primary_worktree.path.as_posix(),
                status.primary_worktree.branch or 'DETACHED',
            )
        return (
            'Primary checkout {0} drifted to {1}. Run '
            '`python -m scripts.checks.check_primary_worktree_branch --repair` first.'
        ).format(
            status.primary_worktree.path.as_posix(),
            status.primary_worktree.branch or 'DETACHED',
        )
    if status.primary_is_current:
        return (
            'Refusing to run autopilot from the primary checkout {0}. '
            'Use a linked task worktree, or run `python -m scripts.run.run_agentic_workflow` '
            'from the primary checkout so it can bootstrap one automatically.'
        ).format(status.primary_worktree.path.as_posix())
    return ''
