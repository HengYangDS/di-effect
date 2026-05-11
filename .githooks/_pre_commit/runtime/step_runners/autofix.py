"""Private pre-commit autofix step-runner helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitAutofixRuntime:
    """Static dependencies for bounded pre-commit autofix reruns."""

    max_rounds: int
    unstaged_files: Callable[[Path], Sequence[str]]
    merge_unique_paths: Callable[[Sequence[str], Sequence[str]], List[str]]
    has_unstaged_overlap: Callable[[Sequence[str], Sequence[str]], bool]
    run_pre_commit_for_scope: Callable[..., subprocess.CompletedProcess]
    stage_paths: Callable[[Path, Sequence[str]], int]
    can_scope_autofix_retry: Callable[[str], bool]
    refresh_governance_manifest: Callable[[Path, Sequence[str]], Optional[str]]


class _PreCommitAutofixState:
    """Mutable state for bounded pre-commit autofix reruns."""

    __slots__ = (
        'baseline_unstaged',
        'governance_manifest_rel_path',
        'reuse_shadow_root',
        'round_index',
        'target_paths',
    )

    def __init__(
        self,
        *,
        baseline_unstaged: Sequence[str],
        target_paths: Sequence[str],
        governance_manifest_rel_path: Optional[str],
        reuse_shadow_root: bool,
    ) -> None:
        self.baseline_unstaged = {
            str(path or '').strip() for path in baseline_unstaged if str(path or '').strip()
        }
        self.target_paths = list(target_paths)
        self.governance_manifest_rel_path = governance_manifest_rel_path
        self.reuse_shadow_root = bool(reuse_shadow_root)
        self.round_index = 0


def _build_pre_commit_autofix_runtime(
    *,
    autofix_retry_limit: int,
    unstaged_files: Callable[[Path], Sequence[str]],
    merge_unique_paths: Callable[[Sequence[str], Sequence[str]], List[str]],
    has_unstaged_overlap: Callable[[Sequence[str], Sequence[str]], bool],
    run_pre_commit_for_scope: Callable[..., subprocess.CompletedProcess],
    stage_paths: Callable[[Path, Sequence[str]], int],
    can_scope_autofix_retry: Callable[[str], bool],
    refresh_governance_manifest: Callable[[Path, Sequence[str]], Optional[str]],
) -> _PreCommitAutofixRuntime:
    """Return bounded autofix rerun dependencies."""
    return _PreCommitAutofixRuntime(
        max_rounds=autofix_retry_limit,
        unstaged_files=unstaged_files,
        merge_unique_paths=merge_unique_paths,
        has_unstaged_overlap=has_unstaged_overlap,
        run_pre_commit_for_scope=run_pre_commit_for_scope,
        stage_paths=stage_paths,
        can_scope_autofix_retry=can_scope_autofix_retry,
        refresh_governance_manifest=refresh_governance_manifest,
    )


def _build_pre_commit_autofix_state(
    repo_root: Path,
    *,
    staged_paths: Sequence[str],
    governance_manifest_rel_path: Optional[str],
    reuse_shadow_root: bool,
    runtime: _PreCommitAutofixRuntime,
) -> _PreCommitAutofixState:
    """Return mutable autofix retry state for one pre-commit run."""
    return _PreCommitAutofixState(
        baseline_unstaged=runtime.unstaged_files(repo_root),
        target_paths=runtime.merge_unique_paths(staged_paths, []),
        governance_manifest_rel_path=governance_manifest_rel_path,
        reuse_shadow_root=reuse_shadow_root,
    )


def _autofix_scoped_paths(
    runtime: _PreCommitAutofixRuntime,
    state: _PreCommitAutofixState,
) -> List[str]:
    """Return the effective scoped rerun paths for one autofix round."""
    if not state.target_paths or runtime.has_unstaged_overlap(
        state.target_paths,
        sorted(state.baseline_unstaged),
    ):
        return []
    return list(state.target_paths)


def _emit_autofix_scope_mode(
    *,
    target_paths: Sequence[str],
    scoped_paths: Sequence[str],
) -> None:
    """Emit the selected scoped or staged-index execution mode."""
    if scoped_paths:
        sys.stdout.write(
            '[pre-commit] file-scoped pre-commit run enabled '
            f'({len(scoped_paths)} path(s), no staged/unstaged overlap).\n'
        )
        return
    if target_paths:
        sys.stdout.write(
            '[pre-commit] falling back to staged-index pre-commit run '
            '(staged/unstaged overlap detected).\n'
        )


def _run_pre_commit_autofix_round(
    repo_root: Path,
    *,
    host_mode: bool,
    shadow_root: Optional[str],
    runtime: _PreCommitAutofixRuntime,
    state: _PreCommitAutofixState,
) -> subprocess.CompletedProcess:
    """Run one bounded pre-commit autofix round."""
    scoped_paths = _autofix_scoped_paths(runtime, state)
    _emit_autofix_scope_mode(
        target_paths=state.target_paths,
        scoped_paths=scoped_paths,
    )
    return runtime.run_pre_commit_for_scope(
        repo_root,
        host_mode=host_mode,
        governance_manifest_rel_path=state.governance_manifest_rel_path,
        target_paths=scoped_paths,
        shadow_root=shadow_root,
        reuse_shadow_root=state.reuse_shadow_root,
    )


def _autofix_modified_paths(
    repo_root: Path,
    *,
    runtime: _PreCommitAutofixRuntime,
    state: _PreCommitAutofixState,
) -> List[str]:
    """Return newly modified unstaged files relative to the current baseline."""
    current_unstaged = set(runtime.unstaged_files(repo_root))
    return sorted(current_unstaged - state.baseline_unstaged)


def _advance_pre_commit_autofix_state(
    repo_root: Path,
    *,
    hook_output: str,
    auto_stage_paths: Sequence[str],
    max_rounds: int,
    runtime: _PreCommitAutofixRuntime,
    state: _PreCommitAutofixState,
) -> None:
    """Advance autofix retry state after staging hook-modified files."""
    if runtime.can_scope_autofix_retry(hook_output):
        state.target_paths = runtime.merge_unique_paths(auto_stage_paths, [])
        sys.stdout.write(
            '[pre-commit] autofix-only failure detected; rerunning modified files only '
            f'({len(state.target_paths)} path(s)).\n'
        )
    else:
        state.target_paths = runtime.merge_unique_paths(state.target_paths, auto_stage_paths)
    state.governance_manifest_rel_path = runtime.refresh_governance_manifest(
        repo_root,
        state.target_paths,
    )
    state.reuse_shadow_root = False
    state.round_index += 1
    sys.stdout.write(
        f'[pre-commit] auto-staged {len(auto_stage_paths)} hook-fixed file(s); rerunning hooks ({state.round_index}/{max_rounds}).\n'
    )
    state.baseline_unstaged = set(runtime.unstaged_files(repo_root))


def _resolve_pre_commit_autofix_retry(
    repo_root: Path,
    *,
    hook_code: int,
    hook_result: subprocess.CompletedProcess,
    max_rounds: int,
    runtime: _PreCommitAutofixRuntime,
    state: _PreCommitAutofixState,
) -> Optional[int]:
    """Return an exit code when autofix retry should stop, else advance state."""
    if hook_code == 0 or state.round_index >= max_rounds:
        return int(hook_code)
    auto_stage_paths = _autofix_modified_paths(
        repo_root,
        runtime=runtime,
        state=state,
    )
    if not auto_stage_paths:
        return int(hook_code)
    stage_code = runtime.stage_paths(repo_root, auto_stage_paths)
    if stage_code != 0:
        return int(stage_code)
    _advance_pre_commit_autofix_state(
        repo_root,
        hook_output=str(hook_result.stdout or ''),
        auto_stage_paths=auto_stage_paths,
        max_rounds=max_rounds,
        runtime=runtime,
        state=state,
    )
    return None


def _run_pre_commit_with_autofix(
    repo_root: Path,
    *,
    host_mode: bool,
    staged_paths: Sequence[str],
    governance_manifest_rel_path: Optional[str],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    runtime: _PreCommitAutofixRuntime,
) -> int:
    """Run pre-commit and auto-restage hook-fixed files within a bounded retry budget."""
    max_rounds = runtime.max_rounds
    state = _build_pre_commit_autofix_state(
        repo_root,
        staged_paths=staged_paths,
        governance_manifest_rel_path=governance_manifest_rel_path,
        reuse_shadow_root=reuse_shadow_root,
        runtime=runtime,
    )
    while True:
        hook_result = _run_pre_commit_autofix_round(
            repo_root,
            host_mode=host_mode,
            shadow_root=shadow_root,
            runtime=runtime,
            state=state,
        )
        retry_exit = _resolve_pre_commit_autofix_retry(
            repo_root,
            hook_code=int(hook_result.returncode),
            hook_result=hook_result,
            max_rounds=max_rounds,
            runtime=runtime,
            state=state,
        )
        if retry_exit is not None:
            return int(retry_exit)
