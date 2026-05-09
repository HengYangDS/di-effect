"""Private pre-commit root-artifact step builders."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import List

from _hook.planning.steps import _build_hook_step
from _hook.planning.steps import _HookStep
from _hook.planning.steps import _HookStepRuntime

from _pre_commit.planning.step_builders.details import _root_artifact_detail

# ============================================================================
# Private Helpers
# ============================================================================


def _root_artifact_steps(
    *,
    root_artifact_required: bool,
    host_safe: Callable[[str], bool],
) -> List[_HookStep]:
    """Return root-artifact maintenance steps for one pre-commit plan."""
    detail = _root_artifact_detail(root_artifact_required)
    return [
        _build_hook_step(
            step_id='root_artifact_policy',
            label='root artifact policy',
            group='structural',
            enabled=root_artifact_required,
            detail=detail,
            stage_key='root_artifact',
            runtime=_HookStepRuntime(host_safe=host_safe('root_artifact_policy')),
        ),
    ]
