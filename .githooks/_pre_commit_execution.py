#!/usr/bin/env python
"""Private pre-commit execution helpers.

Responsibility: centralize pre-commit command construction and bounded autofix rerun behavior.
Usage: imported only by the sibling pre-commit entrypoint.
Boundary: pure orchestration via injected callbacks; no direct repo-global state.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _run_pre_commit_result(  # noqa: PLR0913 - explicit pre-commit execution wiring
    repo_root: Path,
    *,
    host_mode: bool,
    manifest_rel_path: Optional[str],
    target_paths: Optional[Sequence[str]],
    resolve_pre_commit_config_path: Callable[[Path], Path],
    completed_process: Callable[..., object],
    build_pre_commit_env: Callable[..., dict],
    use_scoped_pre_commit_runner: Callable[[Path], bool],
    pre_commit_command: Callable[[], Optional[List[str]]],
    docker_pre_commit_config_arg: Callable[[Path, Path], str],
    docker_shadow_command: Callable[..., List[str]],
    run_with_index_lock_retry_result: Callable[..., object],
    python_executable: str,
    scoped_pre_commit_runner_module: str,
    docker_shadow_exec_module: str,
    docker_gate_service: str,
) -> object:
    """Run pre-commit using host or docker gate depending on policy."""
    config_path = resolve_pre_commit_config_path(repo_root)
    if not config_path.exists():
        return completed_process(['pre-commit', 'run'], return_code=0, lines=[])
    if config_path.name != '.pre-commit-config.yaml':
        sys.stdout.write('[pre-commit] fast config selected: {0}\n'.format(config_path.name))
    pre_commit_env = build_pre_commit_env(manifest_rel_path=manifest_rel_path)
    scoped_paths = [
        str(path or '').strip() for path in (target_paths or []) if str(path or '').strip()
    ]
    file_args = ['--files', *scoped_paths] if scoped_paths else []
    use_scoped_runner = use_scoped_pre_commit_runner(config_path)

    if host_mode:
        if use_scoped_runner:
            command = [
                python_executable,
                '-m',
                scoped_pre_commit_runner_module,
                '--hook-stage',
                'pre-commit',
                '--pre-commit-config',
                str(config_path),
            ]
        else:
            command = pre_commit_command()
            if not command:
                return completed_process(['pre-commit', 'run'], return_code=0, lines=[])
            command = [
                *command,
                'run',
                '--hook-stage',
                'pre-commit',
                '--config',
                str(config_path),
                *file_args,
            ]
        return run_with_index_lock_retry_result(
            command,
            repo_root=repo_root,
            env=pre_commit_env,
        )

    docker_config_arg = docker_pre_commit_config_arg(repo_root, config_path)
    if use_scoped_runner:
        shadow_inner = [
            'python',
            '-m',
            scoped_pre_commit_runner_module,
            '--hook-stage',
            'pre-commit',
            '--pre-commit-config',
            docker_config_arg,
        ]
    else:
        shadow_inner = [
            'python',
            '-m',
            'pre_commit',
            'run',
            '--hook-stage',
            'pre-commit',
            '--config',
            docker_config_arg,
            *file_args,
        ]
    docker_command = docker_shadow_command(
        command=shadow_inner,
        python_executable=python_executable,
        module_name=docker_shadow_exec_module,
        service=docker_gate_service,
        env=pre_commit_env,
        sync_back='worktree',
    )
    return run_with_index_lock_retry_result(
        docker_command,
        repo_root=repo_root,
    )


def _run_pre_commit_with_autofix(  # noqa: PLR0913 - explicit autofix retry wiring
    repo_root: Path,
    *,
    host_mode: bool,
    staged_paths: Sequence[str],
    manifest_rel_path: Optional[str],
    env_int: Callable[..., int],
    autofix_retry_env: str,
    autofix_retry_default: int,
    unstaged_files: Callable[[Path], Sequence[str]],
    merge_unique_paths: Callable[[Sequence[str], Sequence[str]], List[str]],
    has_unstaged_overlap: Callable[[Sequence[str], Sequence[str]], bool],
    run_pre_commit_for_scope: Callable[..., object],
    stage_paths: Callable[[Path, Sequence[str]], int],
    can_scope_autofix_retry: Callable[[str], bool],
    write_changed_files_manifest: Callable[[Path, Sequence[str]], Optional[str]],
) -> int:
    """Run pre-commit and auto-restage hook-fixed files within a bounded retry budget."""
    max_rounds = env_int(
        autofix_retry_env,
        default=autofix_retry_default,
        minimum=0,
    )
    baseline_unstaged = set(unstaged_files(repo_root))
    target_paths = merge_unique_paths(staged_paths, [])
    active_manifest_rel_path = manifest_rel_path
    round_index = 0
    while True:
        scoped_paths = (
            target_paths
            if target_paths and not has_unstaged_overlap(target_paths, baseline_unstaged)
            else []
        )
        if scoped_paths:
            sys.stdout.write(
                '[pre-commit] file-scoped pre-commit run enabled '
                '({0} path(s), no staged/unstaged overlap).\n'.format(len(scoped_paths))
            )
        elif target_paths:
            sys.stdout.write(
                '[pre-commit] falling back to staged-index pre-commit run '
                '(staged/unstaged overlap detected).\n'
            )
        hook_result = run_pre_commit_for_scope(
            repo_root,
            host_mode=host_mode,
            manifest_rel_path=active_manifest_rel_path,
            target_paths=scoped_paths,
        )
        hook_code = int(hook_result.returncode)
        if hook_code == 0:
            return 0
        if round_index >= max_rounds:
            return int(hook_code)
        current_unstaged = set(unstaged_files(repo_root))
        auto_stage_paths = sorted(current_unstaged - baseline_unstaged)
        if not auto_stage_paths:
            return int(hook_code)
        stage_code = stage_paths(repo_root, auto_stage_paths)
        if stage_code != 0:
            return int(stage_code)
        if can_scope_autofix_retry(str(hook_result.stdout or '')):
            target_paths = merge_unique_paths(auto_stage_paths, [])
            sys.stdout.write(
                '[pre-commit] autofix-only failure detected; rerunning modified files only '
                '({0} path(s)).\n'.format(len(target_paths))
            )
        else:
            target_paths = merge_unique_paths(target_paths, auto_stage_paths)
        active_manifest_rel_path = write_changed_files_manifest(repo_root, target_paths)
        round_index += 1
        sys.stdout.write(
            '[pre-commit] auto-staged {0} hook-fixed file(s); rerunning hooks ({1}/{2}).\n'.format(
                len(auto_stage_paths),
                round_index,
                max_rounds,
            )
        )
        baseline_unstaged = set(unstaged_files(repo_root))
