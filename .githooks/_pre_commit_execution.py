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
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from _shadow_batch import _cleanup_shared_shadow_root as _cleanup_shared_shadow_root_impl
from _shadow_batch import _count_reusable_shadow_segment as _count_reusable_shadow_segment_impl
from _shadow_batch import _persistent_shadow_root as _persistent_shadow_root_impl
from _shadow_batch import _prepare_shared_shadow_root as _prepare_shared_shadow_root_impl

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _uses_shared_shadow(step: dict, *, host_mode: bool) -> bool:
    """Return whether one pre-commit step can reuse one prepared shadow root."""
    return not host_mode and bool(step.get('shared_shadow_safe'))


def _count_shared_shadow_segment(
    steps: Sequence[dict],
    start_index: int,
    *,
    default_host_mode: bool,
) -> int:
    """Count consecutive pre-commit steps that can reuse one prepared shadow root."""
    return _count_reusable_shadow_segment_impl(
        steps,
        start_index,
        can_reuse=lambda step: _uses_shared_shadow(
            step,
            host_mode=default_host_mode or bool(step.get('host_safe')),
        ),
    )


def _add_stage_seconds(stage_seconds: Dict[str, float], stage_key: str, elapsed: float) -> None:
    """Accumulate one elapsed duration under one stable stage key."""
    stage_seconds[stage_key] = float(stage_seconds.get(stage_key, 0.0)) + float(elapsed)


def _run_pre_commit_step_groups(  # noqa: C901, PLR0913
    repo_root: Path,
    *,
    runnable_steps: Dict[str, Sequence[dict]],
    host_mode: bool,
    staged_paths: Sequence[str],
    manifest_rel_path: Optional[str],
    stage_seconds: Dict[str, float],
    build_universal_gate_env: Callable[..., dict],
    run_root_artifact_heal: Callable[..., int],
    run_root_artifact_policy: Callable[..., int],
    run_universal_gate_mirror: Callable[..., int],
    run_pre_commit_with_autofix: Callable[..., int],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    docker_shadow_exec_module: str,
    docker_gate_service: str,
) -> int:
    """Run grouped pre-commit steps and reuse one prepared shadow root when safe."""
    for group, group_steps in runnable_steps.items():
        if not group_steps:
            continue
        sys.stdout.write(
            '[pre-commit][{0}] running {1} step(s)...\n'.format(group, len(group_steps))
        )
        shared_shadow_root: Optional[str] = None
        shared_shadow_stage_key: Optional[str] = None
        try:
            for index, step in enumerate(group_steps):
                step_host_mode = host_mode or bool(step.get('host_safe'))
                if (
                    shared_shadow_root is None
                    and _uses_shared_shadow(step, host_mode=step_host_mode)
                    and _count_shared_shadow_segment(
                        group_steps,
                        index,
                        default_host_mode=host_mode,
                    )
                    > 1
                ):
                    shared_shadow_stage_key = str(step.get('stage_key', 'hook_stage'))
                    started_prepare = time.monotonic()
                    shadow_root, prepare_code = _prepare_shared_shadow_root_impl(
                        hook_label='pre-commit',
                        root=repo_root,
                        host_mode=step_host_mode,
                        shared_shadow=True,
                        batch_label='semantic batch',
                        shared_env=build_universal_gate_env(manifest_rel_path=manifest_rel_path),
                        run_command=run_command,
                        docker_shadow_admin_command=docker_shadow_admin_command,
                        python_executable=python_executable,
                        module_name=docker_shadow_exec_module,
                        service=docker_gate_service,
                    )
                    shared_shadow_root = shadow_root
                    _add_stage_seconds(
                        stage_seconds,
                        shared_shadow_stage_key,
                        time.monotonic() - started_prepare,
                    )
                    if prepare_code != 0:
                        return int(prepare_code)
                reuse_shared_shadow = bool(
                    shared_shadow_root and _uses_shared_shadow(step, host_mode=step_host_mode)
                )
                stage_key = str(step.get('stage_key', 'hook_stage'))
                label = str(step.get('label', 'unnamed step'))
                started_step = time.monotonic()
                if label == 'root artifact heal':
                    code = run_root_artifact_heal(repo_root, host_mode=step_host_mode)
                elif label == 'root artifact policy':
                    code = run_root_artifact_policy(repo_root, host_mode=step_host_mode)
                elif label == 'universal gate mirror':
                    code = run_universal_gate_mirror(
                        repo_root,
                        host_mode=step_host_mode,
                        stage='commit',
                        manifest_rel_path=manifest_rel_path,
                        shadow_root=shared_shadow_root if reuse_shared_shadow else None,
                        reuse_shadow_root=reuse_shared_shadow,
                    )
                else:
                    code = run_pre_commit_with_autofix(
                        repo_root,
                        host_mode=step_host_mode,
                        staged_paths=staged_paths,
                        manifest_rel_path=manifest_rel_path,
                        shadow_root=shared_shadow_root if reuse_shared_shadow else None,
                        reuse_shadow_root=reuse_shared_shadow,
                    )
                elapsed = time.monotonic() - started_step
                _add_stage_seconds(
                    stage_seconds,
                    stage_key,
                    elapsed,
                )
                sys.stdout.write(
                    '[pre-commit] {0} finished in {1:.2f}s\n'.format(
                        label,
                        elapsed,
                    )
                )
                next_uses_shared_shadow = index + 1 < len(group_steps) and _uses_shared_shadow(
                    group_steps[index + 1],
                    host_mode=host_mode or bool(group_steps[index + 1].get('host_safe')),
                )
                if shared_shadow_root is not None and not next_uses_shared_shadow:
                    started_cleanup = time.monotonic()
                    _cleanup_shared_shadow_root_impl(
                        hook_label='pre-commit',
                        root=repo_root,
                        shadow_root=shared_shadow_root,
                        run_command=run_command,
                        docker_shadow_admin_command=docker_shadow_admin_command,
                        python_executable=python_executable,
                        module_name=docker_shadow_exec_module,
                        service=docker_gate_service,
                    )
                    if shared_shadow_stage_key:
                        _add_stage_seconds(
                            stage_seconds,
                            shared_shadow_stage_key,
                            time.monotonic() - started_cleanup,
                        )
                    shared_shadow_root = None
                    shared_shadow_stage_key = None
                if code != 0:
                    return int(code)
        finally:
            if shared_shadow_root is not None:
                started_cleanup = time.monotonic()
                _cleanup_shared_shadow_root_impl(
                    hook_label='pre-commit',
                    root=repo_root,
                    shadow_root=shared_shadow_root,
                    run_command=run_command,
                    docker_shadow_admin_command=docker_shadow_admin_command,
                    python_executable=python_executable,
                    module_name=docker_shadow_exec_module,
                    service=docker_gate_service,
                )
                if shared_shadow_stage_key:
                    _add_stage_seconds(
                        stage_seconds,
                        shared_shadow_stage_key,
                        time.monotonic() - started_cleanup,
                    )
    return 0


def _run_pre_commit_result(  # noqa: PLR0913 - explicit pre-commit execution wiring
    repo_root: Path,
    *,
    host_mode: bool,
    manifest_rel_path: Optional[str],
    target_paths: Optional[Sequence[str]],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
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
    effective_shadow_root = str(shadow_root or '').strip() or _persistent_shadow_root_impl(
        repo_root,
        hook_label='pre-commit',
        service=docker_gate_service,
    )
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
        shadow_root=effective_shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        refresh_shadow_root=not reuse_shadow_root,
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
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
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
    active_reuse_shadow_root = bool(reuse_shadow_root)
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
            shadow_root=shadow_root,
            reuse_shadow_root=active_reuse_shadow_root,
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
        active_reuse_shadow_root = False
        round_index += 1
        sys.stdout.write(
            '[pre-commit] auto-staged {0} hook-fixed file(s); rerunning hooks ({1}/{2}).\n'.format(
                len(auto_stage_paths),
                round_index,
                max_rounds,
            )
        )
        baseline_unstaged = set(unstaged_files(repo_root))
