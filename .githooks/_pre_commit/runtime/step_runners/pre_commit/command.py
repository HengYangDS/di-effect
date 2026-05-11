"""Private pre-commit command step-runner orchestration."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import TextIO

from _pre_commit.runtime.step_runners.pre_commit.docker import _run_docker_pre_commit_result
from _pre_commit.runtime.step_runners.pre_commit.host import _empty_pre_commit_result
from _pre_commit.runtime.step_runners.pre_commit.host import _resolve_pre_commit_run_spec
from _pre_commit.runtime.step_runners.pre_commit.host import _run_host_pre_commit_result
from _pre_commit.runtime.step_runners.pre_commit.model import _PreCommitCommandRuntime

# ============================================================================
# Private Helpers
# ============================================================================


def _bind_pre_commit_for_scope(
    *,
    run_pre_commit_result: Callable[..., subprocess.CompletedProcess],
    is_windows_argv_limit_error: Callable[[OSError], bool],
    stdout: TextIO,
) -> Callable[..., subprocess.CompletedProcess]:
    """Return the scope-aware pre-commit runner."""

    def _runner(
        repo_root: Path,
        *,
        host_mode: bool,
        governance_manifest_rel_path: Optional[str],
        target_paths: Sequence[str],
        shadow_root: Optional[str],
        reuse_shadow_root: bool,
    ) -> subprocess.CompletedProcess:
        return _run_pre_commit_for_scope(
            repo_root,
            host_mode=host_mode,
            governance_manifest_rel_path=governance_manifest_rel_path,
            target_paths=target_paths,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
            run_pre_commit_result=run_pre_commit_result,
            is_windows_argv_limit_error=is_windows_argv_limit_error,
            stdout=stdout,
        )

    return _runner


def _run_pre_commit_result(
    repo_root: Path,
    *,
    host_mode: bool,
    governance_manifest_rel_path: Optional[str],
    target_paths: Optional[Sequence[str]],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    runtime: _PreCommitCommandRuntime,
) -> subprocess.CompletedProcess:
    """Run pre-commit using host or docker gate depending on policy."""
    run_spec = _resolve_pre_commit_run_spec(
        repo_root,
        governance_manifest_rel_path=governance_manifest_rel_path,
        target_paths=target_paths,
        runtime=runtime,
    )
    if run_spec is None:
        return _empty_pre_commit_result(runtime)
    if host_mode:
        return _run_host_pre_commit_result(
            repo_root,
            run_spec=run_spec,
            runtime=runtime,
        )
    return _run_docker_pre_commit_result(
        repo_root,
        shadow_root=shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        run_spec=run_spec,
        runtime=runtime,
    )


def _run_pre_commit_for_scope(
    repo_root: Path,
    *,
    host_mode: bool,
    governance_manifest_rel_path: Optional[str],
    target_paths: Sequence[str],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    run_pre_commit_result: Callable[..., subprocess.CompletedProcess],
    is_windows_argv_limit_error: Callable[[OSError], bool],
    stdout: TextIO,
) -> subprocess.CompletedProcess:
    """Run one scoped pre-commit attempt with Windows argv fallback."""
    try:
        return run_pre_commit_result(
            repo_root,
            host_mode=host_mode,
            governance_manifest_rel_path=governance_manifest_rel_path,
            target_paths=target_paths,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
        )
    except OSError as exc:
        if not target_paths or not is_windows_argv_limit_error(exc):
            raise
        stdout.write(
            '[pre-commit] falling back to staged-index pre-commit run '
            '(Windows argv limit exceeded for file-scoped mode).\n'
        )
        return run_pre_commit_result(
            repo_root,
            host_mode=host_mode,
            governance_manifest_rel_path=governance_manifest_rel_path,
            target_paths=[],
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
        )
