"""Pre-push bootstrap runtime assembly."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
import time
from collections.abc import Callable
from collections.abc import Sequence
from functools import partial
from pathlib import Path

import _hook.planning.steps as hook_steps
import _hook.runtime.coordination as hook_coordination
import _hook.runtime.locking as hook_locking
import _hook.runtime.process as hook_process
import _hook.runtime.shadow as hook_shadow
from _hook.planning.steps import _emit_execution_plan
from _hook.planning.steps import _has_runnable_steps
from _hook.planning.steps import _runnable_group_steps
from _hook.repo.governance import _bind_resolved_governance_facts_materializer
from _hook.repo.loading import _load_stdlib_text_module
from _hook.repo.surfaces.docker import AUTONOMY_COMPOSE_PROJECT_NAME
from _hook.repo.surfaces.docker import AUTONOMY_COMPOSE_RELATIVE
from _hook.repo.surfaces.policy import load_branch_promotion_evaluator
from _hook.repo.surfaces.policy import load_branch_promotion_policy
from _hook.repo.surfaces.settings import load_repo_hook_settings_module
from _hook.worktree.primary import _run_primary_worktree_branch_guard
from attrs import frozen

import _pre_push.runtime.control as pre_push_control
from _pre_push.ci_templates import _build_pre_push_scope_runtime_bindings
from _pre_push.ci_templates import _PrePushScopeRuntimeBindings
from _pre_push.ci_templates import _PrePushScopeRuntimeConfig
from _pre_push.planning.bindings import _build_pre_push_planning_runtime_bindings
from _pre_push.planning.bindings import _PrePushPlanningRuntimeBindings
from _pre_push.policy.branch_publication import _build_pre_push_policy_runtime_bindings
from _pre_push.policy.branch_publication import _PrePushPolicyRuntimeBindings
from _pre_push.policy.branch_publication import _PrePushPolicyRuntimeConfig
from _pre_push.policy.finalization import _build_pre_push_finalize_hook
from _pre_push.runtime.guard import _build_pre_push_guard
from _pre_push.runtime.step_runners.execution import _build_pre_push_execution_runtime_bindings
from _pre_push.runtime.step_runners.execution import _PrePushExecutionRuntimeBindings
from _pre_push.runtime.step_runners.execution import _PrePushExecutionRuntimeConfig
from di_effect_tooling.repo.env.resolution import resolve_tools_env_file

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushEntrypointConfig:
    """Stable pre-push entrypoint projection for runtime bootstrap."""

    hook_root: Path
    docker_gate_service: str
    docker_shadow_exec_module: str
    pre_push_guard_relative: Path
    git_ops_guard_relative: Path
    git_ops_guard_timeout_seconds: float
    git_ops_guard_stale_seconds: float
    pre_push_index_lock_stale_seconds: float
    governance_manifest_relative: Path
    timing_events_relative: Path
    budget_defaults: Sequence[tuple[str, float, str]]
    parallel_template_worker_cap: int
    zero_git_sha: str
    push_stdin_ref_field_count: int
    ci_template_scope_prefixes: tuple[str, ...]
    ci_template_scope_paths: set[str]
    branch_policy_bypassed: Callable[[], bool]


@frozen
class _PrePushProcessRuntime:
    """Process-level helpers shared across pre-push runtime assembly."""

    run_command: Callable[..., int]
    run_capture: Callable[..., tuple[int, str, str]]
    git_executable: Callable[[], str]
    repo_root: Callable[[], Path]


@frozen
class _PrePushRuntimeBindings:
    """Bound pre-push runtime helpers assembled from shared process helpers."""

    coordination: hook_coordination._HookCoordinationBindings
    execution_runtime: _PrePushExecutionRuntimeBindings
    planning_runtime: _PrePushPlanningRuntimeBindings
    scope_runtime: _PrePushScopeRuntimeBindings
    policy_runtime: _PrePushPolicyRuntimeBindings
    materialize_resolved_governance_facts: Callable[..., tuple[dict[str, object], str]]


def _build_pre_push_process_runtime(
    *,
    config: _PrePushEntrypointConfig,
) -> _PrePushProcessRuntime:
    """Return shared process helpers for pre-push runtime assembly."""
    return _PrePushProcessRuntime(
        run_command=hook_process._run_command,
        run_capture=hook_process._run_capture,
        git_executable=partial(hook_process._git_executable, which=shutil.which),
        repo_root=config.hook_root.resolve,
    )


def _build_pre_push_coordination_runtime(
    *,
    config: _PrePushEntrypointConfig,
    run_command: object,
    run_capture: object,
) -> object:
    """Return shared coordination bindings for the pre-push hook."""
    return hook_coordination._build_hook_coordination_bindings(
        docker_gate_config=hook_coordination._DockerGateRuntimeConfig(
            host_mode_hint=hook_hints.hook_hint('runtime', 'host'),
            compose_relative=AUTONOMY_COMPOSE_RELATIVE,
            project_name=AUTONOMY_COMPOSE_PROJECT_NAME,
            service=config.docker_gate_service,
            env_file_resolver=resolve_tools_env_file,
            run_command=run_command,
            run_capture=run_capture,
            stderr=sys.stderr,
        ),
        runtime_uses_host=hook_runtime.hook_runtime_uses_host,
        git_ops_guard_relative=config.git_ops_guard_relative,
        git_ops_guard_timeout_seconds=config.git_ops_guard_timeout_seconds,
        git_ops_guard_stale_seconds=config.git_ops_guard_stale_seconds,
    )


def _build_pre_push_execution_runtime(
    *,
    config: _PrePushEntrypointConfig,
    run_command: object,
    run_capture: object,
) -> object:
    """Return bound execution helpers for the pre-push hook."""
    return _build_pre_push_execution_runtime_bindings(
        _PrePushExecutionRuntimeConfig(
            run_command=run_command,
            run_capture=run_capture,
            run_docker_shadow=hook_shadow._run_docker_shadow,
            build_docker_shadow_capture_command=_build_pre_push_shadow_capture_command(
                config=config
            ),
            prepare_docker_shadow=hook_shadow._prepare_docker_shadow,
            cleanup_docker_shadow=hook_shadow._cleanup_docker_shadow,
            service=config.docker_gate_service,
            worker_cap=config.parallel_template_worker_cap,
        ),
    )


def _build_pre_push_planning_runtime() -> object:
    """Return bound planning helpers for the pre-push hook."""
    return _build_pre_push_planning_runtime_bindings(
        hook_name='pre-push',
        emit=sys.stdout.write,
        gate_requirement=hook_steps._steps_require_docker_gate,
    )


def _build_pre_push_scope_runtime(
    *,
    config: _PrePushEntrypointConfig,
    git_executable: object,
    run_capture: object,
) -> object:
    """Return bound scope helpers for the active pre-push runtime."""
    return _build_pre_push_scope_runtime_bindings(
        _PrePushScopeRuntimeConfig(
            stdin=sys.stdin,
            git_executable=git_executable,
            run_capture=run_capture,
            zero_git_sha=config.zero_git_sha,
            stdin_ref_field_count=config.push_stdin_ref_field_count,
            scope_paths=config.ci_template_scope_paths,
            scope_prefixes=config.ci_template_scope_prefixes,
            stdout=sys.stdout,
        )
    )


def _build_pre_push_policy_runtime(
    *,
    config: _PrePushEntrypointConfig,
    git_executable: object,
    repo_root: object,
    run_capture: object,
) -> object:
    """Return bound branch-policy helpers for the pre-push hook."""
    return _build_pre_push_policy_runtime_bindings(
        _PrePushPolicyRuntimeConfig(
            load_branch_promotion_policy=load_branch_promotion_policy,
            run_capture=run_capture,
            git_executable=git_executable,
            repo_root=repo_root,
            load_branch_promotion_evaluator=load_branch_promotion_evaluator,
            zero_git_sha=config.zero_git_sha,
            stdin_ref_field_count=config.push_stdin_ref_field_count,
            branch_policy_bypassed=config.branch_policy_bypassed,
            branch_policy_bypass_hint=hook_settings.hook_pre_push_branch_bypass_hint(),
            streams=(sys.stdout, sys.stderr),
        ),
    )


def _build_pre_push_shadow_capture_command(
    *,
    config: _PrePushEntrypointConfig,
) -> Callable[..., Sequence[str]]:
    """Return the canonical host-side shadow capture launcher."""
    return partial(
        hook_shadow._docker_shadow_command,
        python_executable=sys.executable,
        module_name=config.docker_shadow_exec_module,
    )


def _build_pre_push_finalize_runtime(*, config: _PrePushEntrypointConfig) -> object:
    """Return the canonical pre-push finalization helper."""
    return _build_pre_push_finalize_hook(
        budget_defaults=config.budget_defaults,
        timing_default_relative=config.timing_events_relative,
        hook_timing_enforced=hook_settings.hook_pre_push_timing_enforced,
        stderr=sys.stderr,
    )


def _build_pre_push_primary_worktree_guard(*, run_command: object) -> object:
    """Return the pre-push primary-worktree guard binding."""
    return partial(
        _run_primary_worktree_branch_guard,
        run_command=run_command,
    )


def _reap_pre_push_stale_index_lock(
    root: Path,
    *,
    config: _PrePushEntrypointConfig,
) -> bool:
    """Reap the pre-push stale index lock when it exceeds the policy window."""
    return hook_locking._reap_stale_index_lock(
        root=root,
        stale_seconds=config.pre_push_index_lock_stale_seconds,
        hook_label='pre-push',
    )


def _build_pre_push_guard_runtime(*, config: _PrePushEntrypointConfig) -> object:
    """Return the canonical pre-push file guard."""
    return _build_pre_push_guard(
        guard_relative=config.pre_push_guard_relative,
        open_text=_load_stdlib_text_module().open_text,
    )


def _build_pre_push_runtime_bindings(
    *,
    config: _PrePushEntrypointConfig,
    process_runtime: _PrePushProcessRuntime,
) -> _PrePushRuntimeBindings:
    """Return bound pre-push helpers assembled from shared process helpers."""
    return _PrePushRuntimeBindings(
        coordination=_build_pre_push_coordination_runtime(
            config=config,
            run_command=process_runtime.run_command,
            run_capture=process_runtime.run_capture,
        ),
        execution_runtime=_build_pre_push_execution_runtime(
            config=config,
            run_command=process_runtime.run_command,
            run_capture=process_runtime.run_capture,
        ),
        planning_runtime=_build_pre_push_planning_runtime(),
        scope_runtime=_build_pre_push_scope_runtime(
            config=config,
            git_executable=process_runtime.git_executable,
            run_capture=process_runtime.run_capture,
        ),
        policy_runtime=_build_pre_push_policy_runtime(
            config=config,
            git_executable=process_runtime.git_executable,
            repo_root=process_runtime.repo_root,
            run_capture=process_runtime.run_capture,
        ),
        materialize_resolved_governance_facts=_bind_resolved_governance_facts_materializer(
            governance_manifest_output_path=config.governance_manifest_relative,
        ),
    )


def _assemble_pre_push_runtime(
    *,
    config: _PrePushEntrypointConfig,
    process_runtime: _PrePushProcessRuntime,
    bindings: _PrePushRuntimeBindings,
) -> pre_push_control._PrePushRuntime:
    """Assemble the final pre-push runtime surface."""
    return pre_push_control._PrePushRuntime(
        repo_root=process_runtime.repo_root,
        allow_host_gates=bindings.coordination.allow_host_gates,
        force_docker_gates=hook_runtime.hook_runtime_forces_docker,
        monotonic=time.monotonic,
        stdout=sys.stdout,
        stderr=sys.stderr,
        finalize_pre_push=_build_pre_push_finalize_runtime(config=config),
        run_primary_worktree_guard=_build_pre_push_primary_worktree_guard(
            run_command=process_runtime.run_command,
        ),
        reap_stale_index_lock=partial(
            _reap_pre_push_stale_index_lock,
            config=config,
        ),
        read_push_stdin=bindings.scope_runtime.read_push_stdin,
        run_push_branch_policy=bindings.policy_runtime.run_push_branch_policy,
        resolve_template_check_scope=bindings.scope_runtime.resolve_template_check_scope,
        resolve_template_check_scope_from_payload=(
            bindings.scope_runtime.resolve_template_check_scope_from_payload
        ),
        collect_push_governance_files=bindings.scope_runtime.collect_push_governance_files,
        materialize_resolved_governance_facts=bindings.materialize_resolved_governance_facts,
        build_shared_env=bindings.planning_runtime.build_shared_env,
        build_pre_push_steps=bindings.planning_runtime.build_pre_push_steps,
        emit_execution_plan=_emit_execution_plan,
        has_runnable_steps=_has_runnable_steps,
        resolve_docker_gate_requirement=bindings.planning_runtime.resolve_docker_gate_requirement,
        ensure_docker_gate=bindings.coordination.ensure_docker_gate,
        git_ops_guard=bindings.coordination.git_ops_guard,
        pre_push_guard=_build_pre_push_guard_runtime(config=config),
        runnable_group_steps=_runnable_group_steps,
        materialize_group_steps=bindings.planning_runtime.materialize_group_steps,
        parallel_named_commands=bindings.planning_runtime.parallel_named_commands,
        run_parallel_named_steps=bindings.execution_runtime.run_parallel_named_steps,
        run_serial_named_steps=bindings.execution_runtime.run_serial_named_steps,
        git_ops_guard_relative=config.git_ops_guard_relative,
    )


def _build_pre_push_runtime(
    config: _PrePushEntrypointConfig,
) -> pre_push_control._PrePushRuntime:
    """Build the canonical runtime payload for the private pre-push entrypoint."""
    process_runtime = _build_pre_push_process_runtime(config=config)
    return _assemble_pre_push_runtime(
        config=config,
        process_runtime=process_runtime,
        bindings=_build_pre_push_runtime_bindings(
            config=config,
            process_runtime=process_runtime,
        ),
    )


# ============================================================================
# Module State
# ============================================================================

hook_hints = load_repo_hook_settings_module('hints')
hook_runtime = load_repo_hook_settings_module('runtime')
hook_settings = load_repo_hook_settings_module('pre_push')
