"""Private pre-commit Docker command helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

import _hook.runtime.shadow as hook_shadow_module
from _hook.repo.surfaces.command_plane import _build_public_tool_command

from _pre_commit.runtime.step_runners.pre_commit.model import _PreCommitCommandRuntime
from _pre_commit.runtime.step_runners.pre_commit.model import _PreCommitRunSpec

# ============================================================================
# Private Helpers
# ============================================================================


def _docker_pre_commit_shadow_root(
    repo_root: Path,
    *,
    shadow_root: Optional[str],
    runtime: _PreCommitCommandRuntime,
) -> str:
    """Return the effective docker shadow root for one pre-commit run."""
    return str(shadow_root or '').strip() or hook_shadow_module._persistent_shadow_root(
        repo_root,
        hook_label='pre-commit',
        service=runtime.docker_gate_service,
    )


def _build_docker_pre_commit_command(
    runtime: _PreCommitCommandRuntime,
    *,
    docker_config_arg: str,
    file_args: Sequence[str],
    use_scoped_runner: bool,
) -> List[str]:
    """Return the docker-side pre-commit command."""
    if use_scoped_runner:
        return _build_public_tool_command(
            runtime.scoped_pre_commit_runner_tool_id,
            '--hook-stage',
            'pre-commit',
            '--pre-commit-config',
            docker_config_arg,
        )
    return [
        'pre-commit',
        'run',
        '--hook-stage',
        'pre-commit',
        '--config',
        docker_config_arg,
        *file_args,
    ]


def _run_docker_pre_commit_result(
    repo_root: Path,
    *,
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    run_spec: _PreCommitRunSpec,
    runtime: _PreCommitCommandRuntime,
) -> subprocess.CompletedProcess:
    """Run one pre-commit attempt inside the Docker shadow runtime."""
    docker_config_arg = runtime.docker_pre_commit_config_arg(repo_root, run_spec.config_path)
    effective_shadow_root = _docker_pre_commit_shadow_root(
        repo_root,
        shadow_root=shadow_root,
        runtime=runtime,
    )
    return runtime.run_docker_shadow_result(
        repo_root,
        command=_build_docker_pre_commit_command(
            runtime,
            docker_config_arg=docker_config_arg,
            file_args=run_spec.file_args,
            use_scoped_runner=run_spec.use_scoped_runner,
        ),
        service=runtime.docker_gate_service,
        env=run_spec.pre_commit_env,
        sync_back='worktree',
        shadow_root=effective_shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        refresh_shadow_root=not reuse_shadow_root,
    )
