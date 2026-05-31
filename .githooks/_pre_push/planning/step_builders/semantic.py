"""Private pre-push semantic planning step builders."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from _hook.planning.steps import _build_hook_step
from _hook.planning.steps import _HookStep
from _hook.planning.steps import _HookStepCommands
from _hook.planning.steps import _HookStepRuntime
from _hook.repo.surfaces.command_plane import _build_public_tool_command

from _pre_push.planning.commands import _PrePushSemanticCommands
from _pre_push.planning.step_builders.details import _PrePushPlanDetails

# ============================================================================
# Private Helpers
# ============================================================================


def _collaboration_hardening_step(
    *,
    enabled: bool,
    detail: str,
    host_safe: Callable[[str], bool],
) -> _HookStep:
    """Return the collaboration hardening plan step."""
    command = _build_public_tool_command(
        'repo.opportunity.collaboration-hardening',
        '--no-refresh-cli-metadata',
        '--fail-on-open',
    )
    return _build_hook_step(
        step_id='collaboration_hardening_check',
        label='collaboration hardening check',
        group='structural',
        enabled=enabled,
        detail=detail,
        stage_key='serial_steps',
        runtime=_HookStepRuntime(host_safe=host_safe('collaboration_hardening_check')),
        commands=_HookStepCommands(
            command_host=command,
            command_docker=list(command),
        ),
    )


def _semantic_routing_step(
    *,
    detail: str,
    commands: _PrePushSemanticCommands,
) -> _HookStep:
    """Return the skill activation routing plan step."""
    return _build_hook_step(
        step_id='skill_activation_routing',
        label='skill activation routing',
        group='semantic',
        enabled=True,
        detail=detail,
        stage_key='serial_steps',
        runtime=_HookStepRuntime(host_safe=True, shared_shadow_safe=True),
        commands=_HookStepCommands(
            command_host=commands.skill_activation_host,
            command_docker=commands.skill_activation_docker,
        ),
    )


def _strict_semantic_steps(
    *,
    policy_enabled: bool,
    tests_enabled: bool,
    policy_detail: str,
    tests_detail: str,
    commands: _PrePushSemanticCommands,
    host_safe: Callable[[str], bool],
) -> list[_HookStep]:
    """Return strict-only semantic validation steps."""
    return [
        _build_hook_step(
            step_id='policy_fast_changed_only',
            label='policy changed-only check',
            group='semantic',
            enabled=policy_enabled,
            detail=policy_detail,
            stage_key='serial_steps',
            runtime=_HookStepRuntime(host_safe=host_safe('policy_fast_changed_only')),
            commands=_HookStepCommands(
                command_host=commands.policy_host,
                command_docker=commands.policy_docker,
            ),
        ),
        _build_hook_step(
            step_id='changed_tests_fast',
            label='changed tests fast check',
            group='semantic',
            enabled=tests_enabled,
            detail=tests_detail,
            stage_key='serial_steps',
            runtime=_HookStepRuntime(host_safe=host_safe('changed_tests_fast')),
            commands=_HookStepCommands(
                command_host=commands.changed_tests_host,
                command_docker=commands.changed_tests_docker,
            ),
        ),
    ]


def _full_policy_step(
    *,
    enabled: bool,
    detail: str,
    commands: _PrePushSemanticCommands,
    host_safe: Callable[[str], bool],
) -> _HookStep:
    """Return the trigger-based full policy validation step."""
    return _build_hook_step(
        step_id='policy_full_triggered',
        label='policy full check',
        group='semantic',
        enabled=enabled,
        detail=detail,
        stage_key='policy_full',
        runtime=_HookStepRuntime(host_safe=host_safe('policy_full_triggered')),
        commands=_HookStepCommands(
            command_host=commands.policy_full_host,
            command_docker=commands.policy_full_docker,
        ),
    )


def _core_pre_push_steps(
    *,
    run_hardening: bool,
    details: _PrePushPlanDetails,
    commands: _PrePushSemanticCommands,
    host_safe: Callable[[str], bool],
) -> list[_HookStep]:
    """Return the always-present pre-push semantic steps."""
    return [
        _collaboration_hardening_step(
            enabled=run_hardening,
            detail=details.hardening,
            host_safe=host_safe,
        ),
        _semantic_routing_step(detail=details.routing, commands=commands),
    ]
