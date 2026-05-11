"""Private pre-push template planning step builders."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import List
from typing import Tuple

from _hook.planning.steps import _build_hook_step
from _hook.planning.steps import _HookStep
from _hook.planning.steps import _HookStepCommands
from _hook.planning.steps import _HookStepRuntime
from _hook.repo.surfaces.command_plane import _build_public_tool_command

# ============================================================================
# Private Helpers
# ============================================================================


def _build_template_step(
    *,
    step_id: str,
    label: str,
    tool_id: str,
    command_args: Tuple[str, ...],
    enabled: bool,
    detail: str,
    host_safe: Callable[[str], bool],
) -> _HookStep:
    """Return one hosted CI template validation step."""
    command = _build_public_tool_command(tool_id, *command_args)
    return _build_hook_step(
        step_id=step_id,
        label=label,
        group='integration',
        enabled=enabled,
        detail=detail,
        parallel_safe=True,
        stage_key='template_steps',
        runtime=_HookStepRuntime(
            host_safe=host_safe(step_id),
            shared_shadow_safe=True,
        ),
        commands=_HookStepCommands(
            command_host=command,
            command_docker=list(command),
        ),
    )


def _template_steps(
    *,
    enabled: bool,
    detail: str,
    host_safe: Callable[[str], bool],
) -> List[_HookStep]:
    """Return hosted CI template validation steps."""
    return [
        _build_template_step(
            step_id='hosted_ci_template_sync_check',
            label='hosted CI template sync check',
            tool_id='ci.templates.sync',
            command_args=('--target', 'github,gitlab', '--check'),
            enabled=enabled,
            detail=detail,
            host_safe=host_safe,
        ),
    ]
