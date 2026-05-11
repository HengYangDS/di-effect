"""Pre-commit bootstrap runtime assembly."""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Sequence
from typing import Tuple

import _hook.runtime.coordination as hook_coordination
import _hook.runtime.process as hook_process
import _hook.runtime.shadow as hook_shadow
import _hook.runtime.timing as hook_timing
from _hook.planning.steps import _emit_execution_plan
from _hook.planning.steps import _has_runnable_steps
from _hook.planning.steps import _runnable_group_steps
from _hook.repo.env import _resolve_tools_env_file
from _hook.repo.governance import _bind_resolved_governance_facts_materializer
from _hook.repo.loading import _load_stdlib_text_module
from _hook.repo.surfaces.docker import AUTONOMY_COMPOSE_PROJECT_NAME
from _hook.repo.surfaces.docker import AUTONOMY_COMPOSE_RELATIVE
from _hook.repo.surfaces.settings import load_repo_hook_settings_module
from _hook.worktree.primary import _run_primary_worktree_branch_guard
from _hook.worktree.primary import _run_primary_worktree_mutation_guard

import _pre_commit.runtime.control as pre_commit_control
from _pre_commit.planning.runtime import _build_pre_commit_planning_runtime_bindings
from _pre_commit.planning.runtime import _PreCommitPlanningRuntimeBindings
from _pre_commit.policy.finalization import _build_pre_commit_policy_runtime_bindings
from _pre_commit.policy.finalization import _PreCommitFinalizeRuntimeConfig
from _pre_commit.policy.finalization import _PreCommitPolicyRuntimeBindings
from _pre_commit.runtime.process.retry import _reap_stale_index_lock
from _pre_commit.runtime.process.retry import _run_with_index_lock_retry
from _pre_commit.runtime.process.retry import _run_with_index_lock_retry_result
from _pre_commit.runtime.process.shadow import _run_docker_shadow_result
from _pre_commit.runtime.process.stream import _completed_process
from _pre_commit.runtime.process.stream import _is_windows_argv_limit_error
from _pre_commit.runtime.state import _build_pre_commit_state_runtime_bindings
from _pre_commit.runtime.state import _PreCommitStateRuntimeBindings
from _pre_commit.runtime.step_runners.bindings import _build_pre_commit_action_runtime_bindings
from _pre_commit.runtime.step_runners.bindings import _PreCommitActionRuntimeBindings
from _pre_commit.runtime.step_runners.bindings import _PreCommitActionRuntimeConfig
from _pre_commit.staging import _build_pre_commit_scope_runtime_bindings
from _pre_commit.staging import _PreCommitScopeRuntimeBindings
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitEntrypointConfig:
    """Stable pre-commit entrypoint projection for runtime bootstrap."""

    hook_root: Path
    docker_gate_service: str
    fast_config_relative: Path
    scoped_pre_commit_runner_tool_id: str
    root_artifact_check_ttl_seconds: float
    root_artifact_check_cache_relative: Path
    git_ops_guard_relative: Path
    git_ops_guard_timeout_seconds: float
    git_ops_guard_stale_seconds: float
    governance_manifest_relative: Path
    timing_events_relative: Path
    budget_defaults: Sequence[Tuple[str, float, str]]
    autofix_retry_limit: int
    stage_chunk_size: int
    heavy_hook_ids: Sequence[str]
    force_root_artifact_check: Callable[[], bool]


@frozen
class _PreCommitProcessRuntime:
    """Process-level helpers shared across pre-commit runtime assembly."""

    run_command: Callable[..., object]
    repo_root: Callable[[], Path]


@frozen
class _PreCommitRuntimeBindings:
    """Bound pre-commit helpers assembled from shared process helpers."""

    coordination: hook_coordination._HookCoordinationBindings
    planning_runtime: _PreCommitPlanningRuntimeBindings
    scope_runtime: _PreCommitScopeRuntimeBindings
    policy_runtime: _PreCommitPolicyRuntimeBindings
    state_runtime: _PreCommitStateRuntimeBindings
    action_runtime: _PreCommitActionRuntimeBindings
    materialize_resolved_governance_facts: Callable[..., Tuple[Dict[str, object], str]]


def _build_pre_commit_process_runtime(
    *,
    config: _PreCommitEntrypointConfig,
) -> _PreCommitProcessRuntime:
    """Return shared process helpers for pre-commit runtime assembly."""
    return _PreCommitProcessRuntime(
        run_command=hook_process._run_result,
        repo_root=config.hook_root.resolve,
    )


def _build_pre_commit_coordination_runtime(*, config: _PreCommitEntrypointConfig) -> object:
    """Return shared coordination bindings for the pre-commit hook."""
    return hook_coordination._build_hook_coordination_bindings(
        docker_gate_config=hook_coordination._DockerGateRuntimeConfig(
            host_mode_hint=hook_hints.hook_hint('runtime', 'host'),
            compose_relative=AUTONOMY_COMPOSE_RELATIVE,
            project_name=AUTONOMY_COMPOSE_PROJECT_NAME,
            service=config.docker_gate_service,
            env_file_resolver=_resolve_tools_env_file,
            run_command=hook_process._run_command,
            run_capture=hook_process._run_capture,
            stderr=sys.stderr,
        ),
        runtime_uses_host=hook_runtime.hook_runtime_uses_host,
        git_ops_guard_relative=config.git_ops_guard_relative,
        git_ops_guard_timeout_seconds=config.git_ops_guard_timeout_seconds,
        git_ops_guard_stale_seconds=config.git_ops_guard_stale_seconds,
    )


def _build_pre_commit_planning_runtime(*, config: _PreCommitEntrypointConfig) -> object:
    """Return bound planning helpers for the pre-commit hook."""
    return _build_pre_commit_planning_runtime_bindings(
        hook_name='pre-commit',
        fast_config_relative=config.fast_config_relative,
        heavy_hook_ids=config.heavy_hook_ids,
        emit=sys.stdout.write,
    )


def _build_pre_commit_policy_runtime(
    *,
    config: _PreCommitEntrypointConfig,
    coordination: object,
    planning_runtime: object,
    materialize_resolved_governance_facts: object,
) -> object:
    """Return bound policy helpers for the pre-commit hook."""
    return _build_pre_commit_policy_runtime_bindings(
        allow_host_gates=coordination.allow_host_gates,
        force_docker_gates=hook_runtime.hook_runtime_forces_docker,
        resolve_pre_commit_config_path=planning_runtime.resolve_pre_commit_config_path,
        fast_config_relative_name=config.fast_config_relative.name,
        pre_commit_command=planning_runtime.pre_commit_command,
        materialize_resolved_governance_facts=materialize_resolved_governance_facts,
        finalize_runtime=_PreCommitFinalizeRuntimeConfig(
            budget_defaults=config.budget_defaults,
            timing_default_relative=config.timing_events_relative,
            hook_timing_enforced=hook_settings.hook_pre_commit_timing_enforced,
            shared_finalize_hook=hook_timing._finalize_hook,
            stderr=sys.stderr,
        ),
    )


def _build_pre_commit_state_runtime(*, config: _PreCommitEntrypointConfig) -> object:
    """Return bound state helpers for the pre-commit hook."""
    return _build_pre_commit_state_runtime_bindings(
        cache_relative=config.root_artifact_check_cache_relative,
        ttl_seconds=config.root_artifact_check_ttl_seconds,
        force_root_artifact_check=config.force_root_artifact_check,
        now=time.time,
        open_text=_load_stdlib_text_module().open_text,
    )


def _build_pre_commit_action_runtime(
    *,
    config: _PreCommitEntrypointConfig,
    planning_runtime: object,
    scope_runtime: object,
    policy_runtime: object,
    state_runtime: object,
    run_command: object,
    run_with_index_lock_retry: object,
    run_with_index_lock_retry_result: object,
) -> object:
    """Return bound action helpers for the pre-commit hook."""
    return _build_pre_commit_action_runtime_bindings(
        _PreCommitActionRuntimeConfig(
            docker_gate_service=config.docker_gate_service,
            build_semantic_gate_env=planning_runtime.build_semantic_gate_env,
            run_command=run_command,
            run_docker_shadow_result=_run_docker_shadow_result,
            resolve_pre_commit_config_path=planning_runtime.resolve_pre_commit_config_path,
            completed_process=_completed_process,
            build_pre_commit_env=planning_runtime.build_pre_commit_env,
            use_scoped_pre_commit_runner=planning_runtime.use_scoped_pre_commit_runner,
            pre_commit_command=planning_runtime.pre_commit_command,
            docker_pre_commit_config_arg=planning_runtime.docker_pre_commit_config_arg,
            run_with_index_lock_retry_result=run_with_index_lock_retry_result,
            run_with_index_lock_retry=run_with_index_lock_retry,
            scoped_pre_commit_runner_tool_id=config.scoped_pre_commit_runner_tool_id,
            is_windows_argv_limit_error=_is_windows_argv_limit_error,
            stdout=sys.stdout,
            chunk_size=config.stage_chunk_size,
            autofix_retry_limit=config.autofix_retry_limit,
            unstaged_files=scope_runtime.unstaged_files,
            merge_unique_paths=planning_runtime.merge_unique_paths,
            has_unstaged_overlap=planning_runtime.has_unstaged_overlap,
            can_scope_autofix_retry=planning_runtime.can_scope_autofix_retry,
            refresh_governance_manifest=policy_runtime.refresh_governance_manifest,
            mark_root_artifact_check_success=state_runtime.mark_root_artifact_check_success,
        )
    )


def _build_pre_commit_runtime_bindings(
    *,
    config: _PreCommitEntrypointConfig,
    process_runtime: _PreCommitProcessRuntime,
) -> _PreCommitRuntimeBindings:
    """Return bound pre-commit helpers assembled from shared process helpers."""
    materialize_resolved_governance_facts = _bind_resolved_governance_facts_materializer(
        governance_manifest_output_path=config.governance_manifest_relative,
    )
    coordination = _build_pre_commit_coordination_runtime(config=config)
    planning_runtime = _build_pre_commit_planning_runtime(config=config)
    scope_runtime = _build_pre_commit_scope_runtime_bindings(
        run_command=process_runtime.run_command,
    )
    policy_runtime = _build_pre_commit_policy_runtime(
        config=config,
        coordination=coordination,
        planning_runtime=planning_runtime,
        materialize_resolved_governance_facts=materialize_resolved_governance_facts,
    )
    state_runtime = _build_pre_commit_state_runtime(config=config)
    return _PreCommitRuntimeBindings(
        coordination=coordination,
        planning_runtime=planning_runtime,
        scope_runtime=scope_runtime,
        policy_runtime=policy_runtime,
        state_runtime=state_runtime,
        action_runtime=_build_pre_commit_action_runtime(
            config=config,
            planning_runtime=planning_runtime,
            scope_runtime=scope_runtime,
            policy_runtime=policy_runtime,
            state_runtime=state_runtime,
            run_command=process_runtime.run_command,
            run_with_index_lock_retry=_run_with_index_lock_retry,
            run_with_index_lock_retry_result=_run_with_index_lock_retry_result,
        ),
        materialize_resolved_governance_facts=materialize_resolved_governance_facts,
    )


def _assemble_pre_commit_runtime(
    *,
    config: _PreCommitEntrypointConfig,
    process_runtime: _PreCommitProcessRuntime,
    bindings: _PreCommitRuntimeBindings,
) -> pre_commit_control._PreCommitRuntime:
    """Assemble the final pre-commit runtime surface."""
    return pre_commit_control._PreCommitRuntime(
        repo_root=process_runtime.repo_root,
        monotonic=time.monotonic,
        stdout=sys.stdout,
        stderr=sys.stderr,
        should_use_host_pre_commit=bindings.policy_runtime.should_use_host_pre_commit,
        force_docker_gates=hook_runtime.hook_runtime_forces_docker,
        finalize_pre_commit=bindings.policy_runtime.finalize_pre_commit,
        staged_files=bindings.scope_runtime.staged_files,
        check_violations=bindings.scope_runtime.check_violations,
        resolve_pre_commit_config_path=bindings.planning_runtime.resolve_pre_commit_config_path,
        should_run_root_artifact_check=bindings.state_runtime.should_run_root_artifact_check,
        build_pre_commit_steps=bindings.planning_runtime.build_pre_commit_steps,
        emit_execution_plan=_emit_execution_plan,
        has_runnable_steps=_has_runnable_steps,
        resolve_docker_gate_requirement=bindings.planning_runtime.resolve_docker_gate_requirement,
        reap_stale_index_lock=_reap_stale_index_lock,
        materialize_resolved_governance_facts=bindings.materialize_resolved_governance_facts,
        allow_host_gates=bindings.coordination.allow_host_gates,
        run_primary_worktree_branch_guard=_run_primary_worktree_branch_guard,
        run_primary_worktree_mutation_guard=_run_primary_worktree_mutation_guard,
        run_command=process_runtime.run_command,
        ensure_docker_gate=bindings.coordination.ensure_docker_gate,
        git_ops_guard=bindings.coordination.git_ops_guard,
        runnable_group_steps=_runnable_group_steps,
        build_semantic_gate_env=bindings.planning_runtime.build_semantic_gate_env,
        run_root_artifact_heal=bindings.action_runtime.run_root_artifact_heal,
        run_root_artifact_policy=bindings.action_runtime.run_root_artifact_policy,
        run_skill_activation_routing=bindings.action_runtime.run_skill_activation_routing,
        run_pre_commit_with_autofix=bindings.action_runtime.run_pre_commit_with_autofix,
        docker_gate_service=config.docker_gate_service,
        prepare_docker_shadow=hook_shadow._prepare_docker_shadow,
        cleanup_docker_shadow=hook_shadow._cleanup_docker_shadow,
        git_ops_guard_relative=config.git_ops_guard_relative,
    )


def _build_pre_commit_runtime(
    config: _PreCommitEntrypointConfig,
) -> pre_commit_control._PreCommitRuntime:
    """Build the canonical runtime payload for the private pre-commit entrypoint."""
    process_runtime = _build_pre_commit_process_runtime(config=config)
    return _assemble_pre_commit_runtime(
        config=config,
        process_runtime=process_runtime,
        bindings=_build_pre_commit_runtime_bindings(
            config=config,
            process_runtime=process_runtime,
        ),
    )


# ============================================================================
# Module State
# ============================================================================

hook_hints = load_repo_hook_settings_module('hints')
hook_runtime = load_repo_hook_settings_module('runtime')
hook_settings = load_repo_hook_settings_module('pre_commit')
