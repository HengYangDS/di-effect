"""Private pre-commit host command helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from _hook.repo.surfaces.command_plane import _build_public_tool_command

from _pre_commit.runtime.step_runners.pre_commit.model import _PreCommitCommandRuntime
from _pre_commit.runtime.step_runners.pre_commit.model import _PreCommitRunSpec

# ============================================================================
# Private Helpers
# ============================================================================


def _build_host_pre_commit_command(
    runtime: _PreCommitCommandRuntime,
    *,
    config_path: Path,
    file_args: Sequence[str],
    use_scoped_runner: bool,
) -> Optional[List[str]]:
    """Return the host-side pre-commit command, or `None` when unavailable."""
    if use_scoped_runner:
        return _build_public_tool_command(
            runtime.scoped_pre_commit_runner_tool_id,
            '--hook-stage',
            'pre-commit',
            '--pre-commit-config',
            str(config_path),
        )
    pre_commit_command = runtime.pre_commit_command()
    if not pre_commit_command:
        return None
    return [
        *pre_commit_command,
        'run',
        '--hook-stage',
        'pre-commit',
        '--config',
        str(config_path),
        *file_args,
    ]


def _pre_commit_file_args(target_paths: Optional[Sequence[str]]) -> List[str]:
    """Return normalized `--files` arguments for scoped pre-commit execution."""
    scoped_paths = [
        str(path or '').strip() for path in (target_paths or []) if str(path or '').strip()
    ]
    return ['--files', *scoped_paths] if scoped_paths else []


def _resolve_pre_commit_run_spec(
    repo_root: Path,
    *,
    governance_manifest_rel_path: Optional[str],
    target_paths: Optional[Sequence[str]],
    runtime: _PreCommitCommandRuntime,
) -> Optional[_PreCommitRunSpec]:
    """Return the canonical pre-commit run spec, or `None` when config is absent."""
    config_path = runtime.resolve_pre_commit_config_path(repo_root)
    if not config_path.exists():
        return None
    if config_path.name != '.pre-commit-config.yaml':
        sys.stdout.write(f'[pre-commit] fast config selected: {config_path.name}\n')
    return _PreCommitRunSpec(
        config_path=config_path,
        pre_commit_env=runtime.build_pre_commit_env(
            repo_root=repo_root,
            governance_manifest_rel_path=governance_manifest_rel_path,
        ),
        file_args=_pre_commit_file_args(target_paths),
        use_scoped_runner=runtime.use_scoped_pre_commit_runner(config_path),
    )


def _empty_pre_commit_result(
    runtime: _PreCommitCommandRuntime,
) -> subprocess.CompletedProcess:
    """Return the canonical no-op completed-process payload."""
    return runtime.completed_process(['pre-commit', 'run'], return_code=0, lines=[])


def _run_host_pre_commit_result(
    repo_root: Path,
    *,
    run_spec: _PreCommitRunSpec,
    runtime: _PreCommitCommandRuntime,
) -> subprocess.CompletedProcess:
    """Run one pre-commit attempt on the host toolchain."""
    command = _build_host_pre_commit_command(
        runtime,
        config_path=run_spec.config_path,
        file_args=run_spec.file_args,
        use_scoped_runner=run_spec.use_scoped_runner,
    )
    if command is None:
        return _empty_pre_commit_result(runtime)
    return runtime.run_with_index_lock_retry_result(
        command,
        repo_root=repo_root,
        env=run_spec.pre_commit_env,
    )
