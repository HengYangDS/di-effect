"""Lease command reporting helpers.

Responsibility: render coordination-aware lease command reports from normalized command payloads.
Usage: import from lease command handlers that need consistent report emission.
Boundary: reporting only; lease state mutation stays in sibling command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_action_sections,
)
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload

# ============================================================================
# Public API
# ============================================================================


def emit_coordination_action_report(
    title: str,
    *,
    rows: List[Tuple[str, object]],
    snapshot: object,
    agent_id: str,
    task_id: str = '',
    details: Optional[List[str]] = None,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
) -> None:
    """Emit one action report with current coordination context."""
    awareness = resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label='lease report',
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    sections = coordination_action_sections(
        rows=rows,
        awareness=awareness,
        agent_id=agent_id,
        task_id=task_id,
        details=details,
    )
    emit_report(
        render_report_payload(title, sections),
        report_type='agent_lease',
        report_title=title,
        report_sections=sections,
    )
