"""Policy catalog step payload helper.

Responsibility: provide the catalog-local step declaration DSL for static policy rows.
Usage: import from policy catalog slices and step builders when declaring policy steps.
Boundary: step mapping construction only; runtime env/filter logic stays in workflow support.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.workflow.execution.support.policy_runtime import build_step

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_COMMAND_KIND_MODULE = 'module'
_POLICY_COMMAND_KIND_TOOL = 'tool'

# ============================================================================
# Public API
# ============================================================================


def build_policy_step(
    label: str,
    command: Sequence[str],
    requires: Optional[Sequence[str]] = None,
    modes: Optional[Sequence[str]] = None,
    env: Optional[Mapping[str, str]] = None,
    step_id: Optional[str] = None,
    skip_when_no_changed_files: bool = False,
) -> Dict[str, object]:
    """Build one policy step using the catalog declaration style."""
    return build_step(
        label=label,
        command=command,
        requires=requires,
        modes=modes,
        env=env,
        step_id=step_id,
        skip_when_no_changed_files=skip_when_no_changed_files,
    )


def build_policy_tool_step(
    label: str,
    tool_id: str,
    *args: str,
    requires: Optional[Sequence[str]] = None,
    modes: Optional[Sequence[str]] = None,
    env: Optional[Mapping[str, str]] = None,
    step_id: Optional[str] = None,
    skip_when_no_changed_files: bool = False,
) -> Dict[str, object]:
    """Build one policy step backed by a registered semantic command-plane tool."""
    return build_policy_step(
        label,
        build_policy_tool_command(tool_id, *args),
        requires=requires,
        modes=modes,
        env=env,
        step_id=step_id,
        skip_when_no_changed_files=skip_when_no_changed_files,
    )


def build_policy_module_step(
    label: str,
    module: str,
    *args: str,
    requires: Optional[Sequence[str]] = None,
    modes: Optional[Sequence[str]] = None,
    env: Optional[Mapping[str, str]] = None,
    step_id: Optional[str] = None,
    skip_when_no_changed_files: bool = False,
) -> Dict[str, object]:
    """Build one policy step backed by a registered command-plane module."""
    return build_policy_step(
        label,
        build_policy_module_command(module, *args),
        requires=requires,
        modes=modes,
        env=env,
        step_id=step_id,
        skip_when_no_changed_files=skip_when_no_changed_files,
    )


def build_policy_command(kind: str, target: str, *args: str) -> List[str]:
    """Build one policy-catalog command through the required command-plane registry."""
    if kind == _POLICY_COMMAND_KIND_MODULE:
        return build_required_command_plane_module_command(target, *args)
    if kind == _POLICY_COMMAND_KIND_TOOL:
        return build_required_command_plane_tool_command(target, *args)
    raise ValueError(f'Unsupported policy command kind: {kind}')


def build_policy_module_command(module: str, *args: str) -> List[str]:
    """Build one policy-catalog module command."""
    return build_policy_command(_POLICY_COMMAND_KIND_MODULE, module, *args)


def build_policy_tool_command(tool_id: str, *args: str) -> List[str]:
    """Build one policy-catalog semantic tool command."""
    return build_policy_command(_POLICY_COMMAND_KIND_TOOL, tool_id, *args)
