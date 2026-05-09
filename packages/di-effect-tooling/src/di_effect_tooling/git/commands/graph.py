"""Git graph and patch-equivalence helpers.

Responsibility: centralize read-only Git ancestry and patch-equivalence queries.
Usage: import from repo orchestration and diagnostics that reason about ref landing state.
Boundary: graph inspection only; ref/worktree mutation stays in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import command_failure_message
from di_effect_tooling.process.commands.results.checked import require_command_ok

# ============================================================================
# Types and Constants
# ============================================================================

_GitRunner = Callable[..., object]

# ============================================================================
# Public API
# ============================================================================


def git_is_ancestor(
    root: Path,
    *,
    older: str,
    newer: str,
    run_git_fn: Optional[_GitRunner] = None,
) -> bool:
    """Return whether one ref is an ancestor of another."""
    result = _run_git(
        root,
        ['merge-base', '--is-ancestor', older, newer],
        run_git_fn=run_git_fn,
    )
    if command_ok(result):
        return True
    if command_exit_code(result) == 1:
        return False
    raise RuntimeError(
        command_failure_message(
            f'compare refs {older} and {newer}',
            result,
            default_detail='unknown git merge-base error',
        )
    )


def git_unique_patch_commits(
    root: Path,
    *,
    upstream: str,
    head: str,
    run_git_fn: Optional[_GitRunner] = None,
) -> Tuple[str, ...]:
    """Return commits in ``head`` whose patches are not yet present in ``upstream``."""
    return _git_cherry_commits(
        root,
        upstream=upstream,
        head=head,
        prefix='+ ',
        run_git_fn=run_git_fn,
    )


def git_patch_equivalent_commits(
    root: Path,
    *,
    upstream: str,
    head: str,
    run_git_fn: Optional[_GitRunner] = None,
) -> Tuple[str, ...]:
    """Return commits in ``head`` whose patches already exist in ``upstream``."""
    return _git_cherry_commits(
        root,
        upstream=upstream,
        head=head,
        prefix='- ',
        run_git_fn=run_git_fn,
    )


def git_has_unique_patch_commits(
    root: Path,
    *,
    upstream: str,
    head: str,
    run_git_fn: Optional[_GitRunner] = None,
) -> bool:
    """Return whether ``head`` contains non-equivalent commits versus ``upstream``."""
    return bool(
        git_unique_patch_commits(
            root,
            upstream=upstream,
            head=head,
            run_git_fn=run_git_fn,
        )
    )


def git_ref_is_landed(
    root: Path,
    *,
    branch_ref: str,
    target_ref: str,
    run_git_fn: Optional[_GitRunner] = None,
) -> bool:
    """Return whether every effective patch from ``branch_ref`` is present in ``target_ref``."""
    if git_is_ancestor(
        root,
        older=branch_ref,
        newer=target_ref,
        run_git_fn=run_git_fn,
    ):
        return True
    return not git_has_unique_patch_commits(
        root,
        upstream=target_ref,
        head=branch_ref,
        run_git_fn=run_git_fn,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_git(
    root: Path,
    args: Sequence[str],
    *,
    run_git_fn: Optional[_GitRunner],
) -> object:
    if run_git_fn is not None:
        return run_git_fn(root, list(args), capture_output=True)
    return run_command(
        ['git', *list(args)],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )


def _git_cherry_commits(
    root: Path,
    *,
    upstream: str,
    head: str,
    prefix: str,
    run_git_fn: Optional[_GitRunner],
) -> Tuple[str, ...]:
    result = _run_git(
        root,
        ['cherry', upstream, head],
        run_git_fn=run_git_fn,
    )
    require_command_ok(
        result,
        f'compare patch equivalence for {upstream} and {head}',
        default_detail='unknown git cherry error',
    )
    commits = []
    for line in _git_cherry_lines(result):
        if not line.startswith(prefix):
            continue
        remainder = line[len(prefix) :].strip()
        commit, _, _ = remainder.partition(' ')
        if commit:
            commits.append(commit)
    return tuple(commits)


def _git_cherry_lines(result: object) -> Tuple[str, ...]:
    return tuple(line.strip() for line in command_stdout(result).splitlines() if line.strip())
