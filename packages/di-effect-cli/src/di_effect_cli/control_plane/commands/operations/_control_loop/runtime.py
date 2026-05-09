"""Control-loop runtime support helpers.

Responsibility: Provide shared report emission, observation finalization, and checkout guards.
Usage: Import from control-loop orchestration so loop bodies stay focused on decision flow.
Boundary: Owns runtime support helpers only; watch/pulse/autopilot entrypoints stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload

# ============================================================================
# Public API
# ============================================================================


def emit_runtime_report(
    title: str,
    *,
    rows: Optional[List[Tuple[str, object]]] = None,
    bullets: Optional[List[str]] = None,
    body: Optional[List[str]] = None,
) -> None:
    """Emit a human-facing runtime report to stdout."""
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


def finalize_runtime_event_observation(
    agent_id: str,
    *,
    paths: DynamicValue,
    coordination_task_ids: object = (),
    deps: DynamicValue,
) -> None:
    """Acknowledge runtime-emitted control-plane events and refresh derived views."""
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=deps.resolve_control_plane_snapshot,
        ack_observation_fn=deps.ack_agent_observation,
        sync_control_plane_views_fn=deps.sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        preserve_empty_task_ids=True,
    )


def shared_checkout_session_error(current_root: object = None, *, deps: DynamicValue) -> str:
    """Return shared-worktree agent-session conflicts for the current checkout."""
    return deps.checkout_single_writer_error(current_root)


def autopilot_checkout_error(
    *,
    current_root: object = None,
    evaluate_primary_worktree_branch_fn: Callable[..., DynamicValue],
) -> str:
    """Return a fail-fast error when autopilot runs from the primary checkout."""
    root = Path(str(current_root)).resolve() if current_root is not None else Path.cwd().resolve()
    try:
        status = evaluate_primary_worktree_branch_fn(root, current_root=root)
    except RuntimeError as exc:
        return str(exc)
    if not status.primary_matches_expected:
        if status.primary_is_dirty:
            return (
                'Primary checkout {} drifted to {} and is dirty. Repair the primary worktree '
                'manually before running autopilot.'
            ).format(
                status.primary_worktree.path.as_posix(),
                status.primary_worktree.branch or 'DETACHED',
            )
        return (
            'Primary checkout {} drifted to {}. Run '
            '`di-effect repo check worktree primary-branch --repair` first.'
        ).format(
            status.primary_worktree.path.as_posix(),
            status.primary_worktree.branch or 'DETACHED',
        )
    if status.primary_is_current:
        return (
            f'Refusing to run autopilot from the primary checkout {status.primary_worktree.path.as_posix()}. '
            'Use a linked task worktree, or run `di-effect repo workflow agentic` '
            'from the primary checkout so it can bootstrap one automatically.'
        )
    return ''
