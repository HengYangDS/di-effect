"""Work-tracking command context for policy step building."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_module_command
from di_effect_tooling.repo.runtime.commands.checks.repo.runtime import (
    build_repo_runtime_check_command,
)

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_tooling.repo.policy.catalog.step_builder.request import _PolicyStepBuildRequest

# ============================================================================
# Private Helpers
# ============================================================================


def _build_work_tracking_command_context(
    request: '_PolicyStepBuildRequest',
) -> PolicyStepContext:
    work_tracking_control_plane_lock_command = build_repo_runtime_check_command(
        'work-tracking.control-plane-lock'
    )
    if request.work_tracking_lock_strict_readiness:
        work_tracking_control_plane_lock_command.append('--strict-readiness')
    return {
        'work_tracking_control_plane_lock_command': work_tracking_control_plane_lock_command,
        'work_tracking_provider_contract_command': build_repo_runtime_check_command(
            'work-tracking.provider-contract'
        ),
        'work_tracking_task_closeout_audit_command': build_policy_module_command(
            'di_effect_tooling.repo.task_closeout.cli.audit_task_closeout',
            '--strict',
        ),
    }
