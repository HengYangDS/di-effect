"""Control-plane diagnostics commands.

Responsibility: Produce diagnostic summaries and focus recommendations for control-plane.
Usage: Call run_doctor() or run_focus() from CLI wiring.
Boundary: Pure diagnostics/read selection; `--lease` delegates mutation to lease commands.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_cli.control_plane.commands.lease.leases import run_lease_acquire
from di_effect_cli.control_plane.commands.operations._diagnostic_focus import (
    focus_coordination_actions,
)
from di_effect_cli.control_plane.commands.operations._diagnostic_focus import (
    focus_coordination_summary,
)
from di_effect_cli.control_plane.commands.operations._diagnostic_focus import (
    prioritize_focus_candidate_with_selector,
)
from di_effect_cli.control_plane.commands.operations._focus_runtime import run_focus_with_deps
from di_effect_cli.control_plane.commands.operations.diagnostics.reports import (
    diagnostic_awareness_payload,
)
from di_effect_cli.control_plane.commands.operations.diagnostics.reports import (
    doctor_report_sections,
)
from di_effect_cli.control_plane.commands.operations.diagnostics.reports import (
    execution_mode_warnings,
)
from di_effect_cli.control_plane.commands.operations.diagnostics.reports import (
    focus_report_sections,
)
from di_effect_cli.control_plane.commands.operations.diagnostics.reports import focus_warnings
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_observation_gate,
)
from di_effect_cli.control_plane.core.config import load_score_config
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.constants import OVERLAP_PREVIEW_LIMIT
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.validation import force_note_option
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.analysis.metrics.score import analyze_state
from di_effect_cli.control_plane.state.analysis.metrics.score import select_candidate
from di_effect_cli.control_plane.state.analysis.task.states import build_state_projection
from di_effect_cli.control_plane.state.analysis.task.states import state_projection_counts
from di_effect_cli.control_plane.state.analysis.task.states import state_projection_warnings
from di_effect_cli.control_plane.state.runtime.directives import load_runtime_directive
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.runtime.observation import refresh_agent_presence
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    gated_awareness_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import selected_agent_view
from di_effect_cli.control_plane.state.views.coordination.sync_state.payload import (
    sync_state_payload,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.rendered import unique_rendered_values
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.control_plane.convergence import convergence_remediation
from di_effect_tooling.repo.control_plane.convergence import focus_convergence_gate
from di_effect_tooling.repo.control_plane.directives import summarize_directive_compliance
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_doctor(args: RuntimeNamespace) -> int:
    """Emit control-plane diagnostic summary output."""
    snapshot: DynamicValue = resolve_control_plane_snapshot()
    agent_id = str(get_agent_id(args) or '').strip()
    if agent_id:
        refresh_agent_presence(agent_id, snapshot, enforce_single_writer=False)
        snapshot = _resolve_control_plane_snapshot_after_presence(snapshot)
    awareness = _output_awareness(snapshot, agent_id=agent_id)
    analysis = analyze_state(snapshot.tasks, snapshot.leases)
    directive_summary = summarize_directive_compliance(
        load_runtime_directive(paths=snapshot.paths),
        snapshot.tasks,
        snapshot.heartbeats,
    )
    execution_warnings = execution_mode_warnings(snapshot.execution_mode)
    warnings = unique_rendered_values(
        analysis['warnings']
        + state_projection_warnings(snapshot.tasks, snapshot.projection)
        + list_tokens(awareness.get('warnings'))
        + execution_warnings
        + list_tokens(getattr(snapshot, 'convergence', {}).get('warnings'))
    )
    json_lines = getattr(args, 'json_lines', False)
    if json_lines:
        args.json = True
    if args.json:
        awareness_payload = diagnostic_awareness_payload(
            awareness,
            agent_id=agent_id,
        )
        payload = {
            'summary': {
                'total': sum(snapshot.status_counts.values()),
                'now': snapshot.status_counts['now'],
                'next': snapshot.status_counts['next'],
                'blocked': snapshot.status_counts['blocked'],
                'done': snapshot.status_counts['done'],
                'leases': len(snapshot.leases),
                'stale_leases': len([c for c in snapshot.leases.values() if c.get('stale')]),
                'state_projection': snapshot.projection_counts,
                'awareness': awareness_payload.get('summary') or {},
            },
            'execution_mode': snapshot.execution_mode,
            'convergence': getattr(snapshot, 'convergence', {}),
            'remediation': convergence_remediation(getattr(snapshot, 'convergence', {})),
            'directive': directive_summary or None,
            'sync_state': sync_state_payload(snapshot, awareness=awareness, agent_id=agent_id),
            'awareness': awareness_payload,
            'warnings': warnings,
            'suggestions': analysis['suggestions'],
        }
        emit_json(payload, json_lines=json_lines)
        return 0

    sections = doctor_report_sections(
        snapshot.status_counts,
        snapshot.leases,
        snapshot.projection_counts,
        warnings,
        analysis,
        snapshot.execution_mode,
        getattr(snapshot, 'convergence', {}),
        directive_summary,
        awareness,
        agent_id=agent_id,
    )
    emit_report(
        render_report_payload('Control Plane Diagnostics', sections),
        report_type='control_plane_diagnostics',
        report_title='Control Plane Diagnostics',
        report_sections=sections,
    )
    return 0


def run_focus(args: RuntimeNamespace) -> int:
    """Recommend the next control-plane task and optionally acquire its lease."""
    snapshot: DynamicValue = resolve_control_plane_snapshot()
    agent_id = str(get_agent_id(args) or '').strip()
    if agent_id:
        refresh_agent_presence(agent_id, snapshot, enforce_single_writer=False)
        snapshot = _resolve_control_plane_snapshot_after_presence(snapshot)
    return run_focus_with_deps(
        args,
        snapshot=snapshot,
        deps=_focus_runtime_deps(),
    )


def prioritize_focus_candidate(
    candidate: Optional[Dict[str, object]],
    *,
    snapshot: Optional[DynamicValue] = None,
    awareness: Dict[str, object],
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, object],
    agent_id: str,
) -> Optional[Dict[str, object]]:
    """Apply coordination-priority overrides before returning one focus candidate."""
    return prioritize_focus_candidate_with_selector(
        candidate,
        snapshot=snapshot,
        awareness=awareness,
        tasks=tasks,
        leases=leases,
        include_stale=include_stale,
        avoid_overlap=avoid_overlap,
        score_config=score_config,
        agent_id=agent_id,
        select_candidate_fn=select_candidate,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_control_plane_snapshot_after_presence(snapshot: DynamicValue) -> DynamicValue:
    """Return a fresh snapshot after presence refresh, tolerating simple test resolvers."""
    try:
        return resolve_control_plane_snapshot(paths=getattr(snapshot, 'paths', None))
    except TypeError:
        return resolve_control_plane_snapshot()


def _focus_runtime_deps() -> RuntimeNamespace:
    """Return the injected dependency surface for the focus runtime."""
    return RuntimeNamespace(
        agent_id_required_message=AGENT_ID_REQUIRED_MESSAGE,
        build_state_projection=build_state_projection,
        diagnostic_awareness_payload=diagnostic_awareness_payload,
        emit_json=emit_json,
        emit_report=emit_report,
        fail=fail,
        focus_coordination_actions=focus_coordination_actions,
        focus_coordination_summary=focus_coordination_summary,
        focus_convergence_gate=focus_convergence_gate,
        focus_report_sections=focus_report_sections,
        focus_warnings=focus_warnings,
        force_note_option=force_note_option,
        gated_awareness_payload=gated_awareness_payload,
        get_agent_id=get_agent_id,
        load_score_config=load_score_config,
        output_awareness=_output_awareness,
        overlap_preview_limit=OVERLAP_PREVIEW_LIMIT,
        prioritize_focus_candidate=prioritize_focus_candidate,
        project_agent_awareness=project_agent_awareness,
        render_report_payload=render_report_payload,
        resolve_agent_observation_gate=resolve_agent_observation_gate,
        run_lease_acquire=run_lease_acquire,
        section_payload=section_payload,
        select_candidate=select_candidate,
        sync_state_payload=sync_state_payload,
        convergence_remediation=convergence_remediation,
        selected_agent_view=selected_agent_view,
        state_projection_counts=state_projection_counts,
    )


def _output_awareness(snapshot: DynamicValue, *, agent_id: str) -> Dict[str, object]:
    return resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label=f'diagnostic report for {agent_id}',
        project_awareness_fn=project_agent_awareness,
    )
