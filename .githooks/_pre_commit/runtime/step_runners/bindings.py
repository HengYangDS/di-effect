"""Private pre-commit step-runner runtime bindings."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO

from _pre_commit.runtime.step_runners.autofix import _build_pre_commit_autofix_runtime
from _pre_commit.runtime.step_runners.autofix import _run_pre_commit_with_autofix
from _pre_commit.runtime.step_runners.pre_commit.command import _bind_pre_commit_for_scope
from _pre_commit.runtime.step_runners.pre_commit.command import _run_pre_commit_result
from _pre_commit.runtime.step_runners.pre_commit.model import _PreCommitCommandRuntime
from _pre_commit.runtime.step_runners.pre_commit.staging import _bind_stage_paths
from _pre_commit.runtime.step_runners.root_artifact import _run_root_artifact_heal
from _pre_commit.runtime.step_runners.root_artifact import _run_root_artifact_policy
from _pre_commit.runtime.step_runners.semantic import _build_semantic_action_runtime
from _pre_commit.runtime.step_runners.semantic import _run_skill_activation_routing
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitActionRuntimeBindings:
    """Bound action/execution helpers for one pre-commit runtime assembly."""

    run_pre_commit_result: Callable[..., subprocess.CompletedProcess]
    run_pre_commit_for_scope: Callable[..., subprocess.CompletedProcess]
    run_skill_activation_routing: Callable[..., int]
    stage_paths: Callable[[Path, Sequence[str]], int]
    run_pre_commit_with_autofix: Callable[..., int]
    run_root_artifact_heal: Callable[..., int]
    run_root_artifact_policy: Callable[..., int]


@frozen
class _PreCommitActionRuntimeConfig:
    """Configuration for one pre-commit action binding set."""

    docker_gate_service: str
    build_semantic_gate_env: Callable[..., Dict[str, str]]
    run_command: Callable[..., subprocess.CompletedProcess]
    run_docker_shadow_result: Callable[..., subprocess.CompletedProcess]
    resolve_pre_commit_config_path: Callable[[Path], Path]
    completed_process: Callable[..., subprocess.CompletedProcess]
    build_pre_commit_env: Callable[..., dict]
    use_scoped_pre_commit_runner: Callable[[Path], bool]
    pre_commit_command: Callable[[], Optional[List[str]]]
    docker_pre_commit_config_arg: Callable[[Path, Path], str]
    run_with_index_lock_retry_result: Callable[..., subprocess.CompletedProcess]
    run_with_index_lock_retry: Callable[..., int]
    scoped_pre_commit_runner_tool_id: str
    is_windows_argv_limit_error: Callable[[OSError], bool]
    stdout: TextIO
    chunk_size: int
    autofix_retry_limit: int
    unstaged_files: Callable[[Path], Sequence[str]]
    merge_unique_paths: Callable[[Sequence[str], Sequence[str]], List[str]]
    has_unstaged_overlap: Callable[[Sequence[str], Sequence[str]], bool]
    can_scope_autofix_retry: Callable[[str], bool]
    refresh_governance_manifest: Callable[[Path, Sequence[str]], Optional[str]]
    mark_root_artifact_check_success: Callable[[Path], None]


@frozen
class _PreCommitScopedRunBindings:
    """Bound staged pre-commit execution helpers."""

    run_pre_commit_result: Callable[..., subprocess.CompletedProcess]
    run_pre_commit_for_scope: Callable[..., subprocess.CompletedProcess]
    stage_paths: Callable[[Path, Sequence[str]], int]
    run_pre_commit_with_autofix: Callable[..., int]


@frozen
class _PreCommitSemanticActionBindings:
    """Bound semantic hook actions."""

    run_skill_activation_routing: Callable[..., int]


@frozen
class _PreCommitRootArtifactBindings:
    """Bound root-artifact action helpers."""

    run_root_artifact_heal: Callable[..., int]
    run_root_artifact_policy: Callable[..., int]


def _build_pre_commit_action_runtime_bindings(
    config: _PreCommitActionRuntimeConfig,
) -> _PreCommitActionRuntimeBindings:
    """Return bound action/execution helpers for one pre-commit runtime assembly."""
    scoped_run_bindings = _build_scoped_run_bindings(config)
    semantic_bindings = _build_semantic_action_bindings(config)
    root_artifact_bindings = _build_root_artifact_bindings(config)
    return _PreCommitActionRuntimeBindings(
        run_pre_commit_result=scoped_run_bindings.run_pre_commit_result,
        run_pre_commit_for_scope=scoped_run_bindings.run_pre_commit_for_scope,
        run_skill_activation_routing=semantic_bindings.run_skill_activation_routing,
        stage_paths=scoped_run_bindings.stage_paths,
        run_pre_commit_with_autofix=scoped_run_bindings.run_pre_commit_with_autofix,
        run_root_artifact_heal=root_artifact_bindings.run_root_artifact_heal,
        run_root_artifact_policy=root_artifact_bindings.run_root_artifact_policy,
    )


def _build_scoped_run_bindings(
    config: _PreCommitActionRuntimeConfig,
) -> _PreCommitScopedRunBindings:
    """Return bound staged pre-commit execution helpers."""
    run_pre_commit_result = partial(
        _run_pre_commit_result,
        runtime=_PreCommitCommandRuntime(
            resolve_pre_commit_config_path=config.resolve_pre_commit_config_path,
            completed_process=config.completed_process,
            build_pre_commit_env=config.build_pre_commit_env,
            use_scoped_pre_commit_runner=config.use_scoped_pre_commit_runner,
            pre_commit_command=config.pre_commit_command,
            docker_pre_commit_config_arg=config.docker_pre_commit_config_arg,
            run_docker_shadow_result=config.run_docker_shadow_result,
            run_with_index_lock_retry_result=config.run_with_index_lock_retry_result,
            scoped_pre_commit_runner_tool_id=config.scoped_pre_commit_runner_tool_id,
            docker_gate_service=config.docker_gate_service,
        ),
    )
    run_pre_commit_for_scope = _bind_pre_commit_for_scope(
        run_pre_commit_result=run_pre_commit_result,
        is_windows_argv_limit_error=config.is_windows_argv_limit_error,
        stdout=config.stdout,
    )
    stage_paths = _bind_stage_paths(
        chunk_size=config.chunk_size,
        run_with_index_lock_retry=config.run_with_index_lock_retry,
    )
    return _PreCommitScopedRunBindings(
        run_pre_commit_result=run_pre_commit_result,
        run_pre_commit_for_scope=run_pre_commit_for_scope,
        stage_paths=stage_paths,
        run_pre_commit_with_autofix=partial(
            _run_pre_commit_with_autofix,
            runtime=_build_pre_commit_autofix_runtime(
                autofix_retry_limit=config.autofix_retry_limit,
                unstaged_files=config.unstaged_files,
                merge_unique_paths=config.merge_unique_paths,
                has_unstaged_overlap=config.has_unstaged_overlap,
                run_pre_commit_for_scope=run_pre_commit_for_scope,
                stage_paths=stage_paths,
                can_scope_autofix_retry=config.can_scope_autofix_retry,
                refresh_governance_manifest=config.refresh_governance_manifest,
            ),
        ),
    )


def _build_semantic_action_bindings(
    config: _PreCommitActionRuntimeConfig,
) -> _PreCommitSemanticActionBindings:
    """Return bound semantic hook actions."""
    semantic_runtime = _build_semantic_action_runtime(
        run_command=config.run_command,
        run_docker_shadow_result=config.run_docker_shadow_result,
        docker_gate_service=config.docker_gate_service,
    )
    return _PreCommitSemanticActionBindings(
        run_skill_activation_routing=partial(
            _run_skill_activation_routing,
            build_semantic_gate_env=config.build_semantic_gate_env,
            runtime=semantic_runtime,
        ),
    )


def _build_root_artifact_bindings(
    config: _PreCommitActionRuntimeConfig,
) -> _PreCommitRootArtifactBindings:
    """Return bound root-artifact actions."""
    return _PreCommitRootArtifactBindings(
        run_root_artifact_heal=partial(
            _run_root_artifact_heal,
            run_command=config.run_command,
        ),
        run_root_artifact_policy=partial(
            _run_root_artifact_policy,
            run_command=config.run_command,
            mark_root_artifact_check_success=config.mark_root_artifact_check_success,
        ),
    )
