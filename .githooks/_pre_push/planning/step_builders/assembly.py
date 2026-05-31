"""Private pre-push planning step assembly helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from _hook.planning.steps import _HookStep
from attrs import frozen

from _pre_push.planning.commands import _pre_push_semantic_commands
from _pre_push.planning.commands import _PrePushSemanticCommands
from _pre_push.planning.step_builders.details import _load_host_safe_predicate
from _pre_push.planning.step_builders.details import _pre_push_detail_bundle
from _pre_push.planning.step_builders.details import _PrePushPlanDetails
from _pre_push.planning.step_builders.details import _require_governance_manifest
from _pre_push.planning.step_builders.semantic import _core_pre_push_steps
from _pre_push.planning.step_builders.semantic import _full_policy_step
from _pre_push.planning.step_builders.semantic import _strict_semantic_steps
from _pre_push.planning.step_builders.templates import _template_steps

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushPlanContext:
    """Resolved planning context shared across pre-push step assembly."""

    strict_mode: bool
    run_hardening: bool
    template_checks_required: bool
    full_policy_required: bool
    host_safe: Callable[[str], bool]
    details: _PrePushPlanDetails
    commands: _PrePushSemanticCommands


def _build_pre_push_plan_context(
    *,
    strict_mode: bool,
    run_hardening: bool,
    template_checks_required: bool,
    full_policy_required: bool,
    governance_manifest_rel_path: str,
) -> _PrePushPlanContext:
    """Resolve normalized planning context for one pre-push run."""
    return _PrePushPlanContext(
        strict_mode=strict_mode,
        run_hardening=run_hardening,
        template_checks_required=template_checks_required,
        full_policy_required=full_policy_required,
        host_safe=_load_host_safe_predicate(policy_key='PRE_PUSH_HOST_SAFE_STEPS'),
        details=_pre_push_detail_bundle(
            strict_mode=strict_mode,
            run_hardening=run_hardening,
            template_checks_required=template_checks_required,
            full_policy_required=full_policy_required,
        ),
        commands=_pre_push_semantic_commands(
            governance_manifest_rel_path=governance_manifest_rel_path,
        ),
    )


def _optional_pre_push_steps(
    context: _PrePushPlanContext,
) -> list[_HookStep]:
    """Return optional strict semantic and template validation steps."""
    return [
        *_strict_semantic_steps(
            policy_enabled=context.strict_mode and not context.full_policy_required,
            tests_enabled=context.strict_mode or context.full_policy_required,
            policy_detail=context.details.strict,
            tests_detail=(
                context.details.full_policy
                if context.full_policy_required
                else context.details.strict
            ),
            commands=context.commands,
            host_safe=context.host_safe,
        ),
        _full_policy_step(
            enabled=context.full_policy_required,
            detail=context.details.full_policy,
            commands=context.commands,
            host_safe=context.host_safe,
        ),
        *_template_steps(
            enabled=context.strict_mode or context.template_checks_required,
            detail=context.details.integration,
            host_safe=context.host_safe,
        ),
    ]


def _build_pre_push_steps(
    *,
    strict_mode: bool,
    run_hardening: bool,
    template_checks_required: bool,
    full_policy_required: bool = False,
    governance_manifest_rel_path: str | None = None,
) -> list[_HookStep]:
    """Build grouped pre-push step payloads."""
    context = _build_pre_push_plan_context(
        strict_mode=strict_mode,
        run_hardening=run_hardening,
        template_checks_required=template_checks_required,
        full_policy_required=full_policy_required,
        governance_manifest_rel_path=_require_governance_manifest(governance_manifest_rel_path),
    )
    return _core_pre_push_steps(
        run_hardening=context.run_hardening,
        details=context.details,
        commands=context.commands,
        host_safe=context.host_safe,
    ) + _optional_pre_push_steps(context)
