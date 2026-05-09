"""Autonomy rollout planning projection helpers.

Responsibility: project declarative stage specs into normalized command rows.
Usage: call from rollout assembly modules when a spec has no custom projection.
Boundary: command-row construction only; no execution or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.autonomy.rollout.planning.primitives.model import StageCommandSpec
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Public API
# ============================================================================


def build_standard_stage_row(
    spec: StageCommandSpec,
    *,
    python_executable: str,
    metadata: Dict[str, object],
    mode: str = '',
) -> Optional[Dict[str, object]]:
    """Build one generic stage row from a declarative spec."""
    args = spec.selected_args(mode=mode)
    if spec.kind == 'tool':
        command = build_required_command_plane_tool_command(spec.target, *args)
    elif spec.kind == 'module':
        command = [python_executable, '-m', spec.target, *args]
    elif spec.kind == 'public_module':
        command = [python_executable, 'public', spec.target, *args]
    else:
        return None
    return build_command_row(command, **metadata)
