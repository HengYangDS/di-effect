"""Full rollout custom-kind row projection.

Responsibility: project full-rollout custom command kinds into normalized rows.
Usage: call build_kind_row from full rollout assembly.
Boundary: command construction only; no execution or report writing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.autonomy.rollout.planning.primitives.model import StageCommandSpec
from di_effect_tooling.repo.autonomy.rollout.planning.projection.assembly import (
    build_standard_stage_row,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Public API
# ============================================================================


def build_autonomy_service_exec_command(*, service_name: str, inner_command: list) -> list:
    """Build an autonomy service execution command."""
    return ['docker', 'compose', 'exec', service_name, *list(inner_command)]


def build_tool_stage_row(
    tool_id: str,
    *args: str,
    python_executable: str,
    **metadata: object,
) -> Dict[str, object]:
    """Build one public command-plane tool row."""
    _ = python_executable
    return build_command_row(
        build_required_command_plane_tool_command(tool_id, *args),
        **metadata,
    )


def build_public_module_stage_row(
    module_name: str,
    *args: str,
    python_executable: str,
    **metadata: object,
) -> Dict[str, object]:
    """Build one public-module row for a repo-owned module command."""
    return build_command_row([python_executable, 'public', module_name, *args], **metadata)


def build_kind_row(
    spec: StageCommandSpec,
    *,
    python_executable: str,
    metadata: Dict[str, object],
    mode: str = '',
) -> Optional[Dict[str, object]]:
    """Build one row for a full-rollout stage spec."""
    return build_standard_stage_row(
        spec,
        python_executable=python_executable,
        metadata=metadata,
        mode=mode,
    )
