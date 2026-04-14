"""Git worktree runtime helpers.

Responsibility: Discover and enforce the primary-worktree branch invariant.
Usage: Import from scripts and hooks that manage repo-local worktree orchestration.
Boundary: Reads git worktree state and mutates branch state only via explicit repair helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands import git_head_branch
from di_effect_tooling.git.commands import git_head_sha
from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo._branch_naming_common import resolve_branch_role_suffix
from di_effect_tooling.repo._worktree_common import build_default_worktree_path
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_AGENT_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_INTEGRATION_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_TASK_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.integration_branch import build_integration_checkout_args

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PRIMARY_WORKTREE_AUTOFIX_ENV',
    'PrimaryWorktreeStatus',
    'WorktreeInfo',
    'build_default_task_worktree_path',
    'build_default_agent_worktree_path',
    'describe_task_worktree_binding',
    'evaluate_primary_worktree_branch',
    'list_git_worktrees',
    'normalize_task_branch_name',
    'normalize_agent_branch_name',
    'primary_integration_branch',
    'prune_git_worktrees',
    'repair_primary_worktree_branch',
]

# ============================================================================
# Types and Constants
# ============================================================================

PRIMARY_WORKTREE_AUTOFIX_ENV = 'DI_EFFECT_PRIMARY_WORKTREE_AUTOFIX_ACTIVE'


class WorktreeInfo(NamedTuple):
    """Structured worktree row from ``git worktree list --porcelain``.

    Attributes:
        path (Path): Worktree root path.
        head (str): Resolved HEAD SHA for the worktree row.
        branch (str): Normalized branch name, or empty when detached.
        is_detached (bool): Whether the worktree row is detached.
        is_bare (bool): Whether the worktree row represents a bare checkout.
        is_primary (bool): Whether the worktree is the primary checkout.
        is_prunable (bool): Whether Git marked the worktree metadata as prunable.
        prunable_reason (str): Optional Git-provided reason for the prunable state.
    """

    path: Path
    head: str
    branch: str
    is_detached: bool
    is_bare: bool
    is_primary: bool
    is_prunable: bool = False
    prunable_reason: str = ''


class PrimaryWorktreeStatus(NamedTuple):
    """Resolved primary-worktree branch status for one checkout context.

    Attributes:
        current_root (Path): Current checkout root being evaluated.
        expected_branch (str): Canonical integration branch expected for the primary checkout.
        primary_worktree (WorktreeInfo): Primary worktree row.
        current_worktree (WorktreeInfo): Current checkout row.
        primary_is_current (bool): Whether the current checkout is the primary worktree.
        primary_is_dirty (bool): Whether the primary worktree has local modifications.
        primary_matches_expected (bool): Whether the primary worktree already matches the expected branch.
    """

    current_root: Path
    expected_branch: str
    primary_worktree: WorktreeInfo
    current_worktree: WorktreeInfo
    primary_is_current: bool
    primary_is_dirty: bool
    primary_matches_expected: bool


# ============================================================================
# Public API
# ============================================================================


def primary_integration_branch() -> str:
    """Return the canonical primary integration branch token.

    Returns:
        str: Canonical integration branch name.

    Raises:
        RuntimeError: If the branch-promotion policy does not expose a valid integration branch.
    """
    if not BRANCH_PROMOTION_INTEGRATION_BRANCHES:
        raise RuntimeError('Branch promotion policy must declare at least one integration branch.')
    token = normalize_branch_name(BRANCH_PROMOTION_INTEGRATION_BRANCHES[0])
    if not token:
        raise RuntimeError('First integration branch token resolved to empty.')
    return token


def normalize_task_branch_name(value: object) -> str:
    """Normalize one task branch token to ``task/<slug>``.

    Args:
        value (object): Candidate task branch token.

    Returns:
        str: Normalized ``task/<slug>`` branch name.

    Raises:
        ValueError: If the candidate branch token is empty or violates task-branch rules.
    """
    token = normalize_branch_name(value).strip().strip('/')
    if token in BRANCH_PROMOTION_INTEGRATION_BRANCHES or token in BRANCH_PROMOTION_RELEASE_BRANCHES:
        raise ValueError('Task branch must not reuse protected integration or release branches.')
    task_prefix = BRANCH_PROMOTION_TASK_BRANCH_PREFIX
    suffix = resolve_branch_role_suffix(
        value,
        prefix=task_prefix,
        empty_message='Task branch name must be non-empty.',
        missing_suffix_message=f'Task branch name must include a suffix after {task_prefix}.',
        invalid_pattern_message=f'Task worktree branches must use {task_prefix}* naming.',
    )
    return '{0}{1}'.format(task_prefix, suffix)


def normalize_agent_branch_name(agent_id: str, task_id: str) -> str:
    """Normalize one agent branch token to ``agent/<agent_id>/<task_id>``.

    Args:
        agent_id (str): Agent identifier.
        task_id (str): Task identifier.

    Returns:
        str: Normalized ``agent/<agent_id>/<task_id>`` branch name.
    """
    agent_prefix = BRANCH_PROMOTION_AGENT_BRANCH_PREFIX
    agent_slug = normalize_branch_name(agent_id).strip().strip('/')
    task_slug = normalize_branch_name(task_id).strip().strip('/')
    return '{0}{1}/{2}'.format(agent_prefix, agent_slug, task_slug)


def build_default_task_worktree_path(primary_root: Path, branch_name: object) -> Path:
    """Return the canonical sibling path for one task worktree.

    Args:
        primary_root (Path): Primary checkout root.
        branch_name (object): Candidate task branch token.

    Returns:
        Path: Canonical sibling worktree path for the task branch.
    """
    normalized_branch = normalize_task_branch_name(branch_name)
    return build_default_worktree_path(primary_root, normalized_branch)


def build_default_agent_worktree_path(primary_root: Path, agent_id: str, task_id: str) -> Path:
    """Return the canonical sibling path for one agent worktree.

    Args:
        primary_root (Path): Primary checkout root.
        agent_id (str): Agent identifier.
        task_id (str): Task identifier.

    Returns:
        Path: Canonical sibling worktree path for the agent branch.
    """
    normalized_branch = normalize_agent_branch_name(agent_id, task_id)
    return build_default_worktree_path(primary_root, normalized_branch)


def describe_task_worktree_binding(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> '_TaskWorktreeBinding':
    """Return the current checkout binding for one task branch.

    Args:
        root (Path): Repository root.
        branch_name (object): Candidate task branch token.
        current_root (Optional[Path]): Current checkout root when evaluating from a linked worktree.
        expected_primary_branch (Optional[str]): Explicit expected primary branch override.

    Returns:
        _TaskWorktreeBinding: Resolved task-branch binding for the current checkout context.
    """
    primary_status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    task_branch = normalize_task_branch_name(branch_name)
    current_branch = str(primary_status.current_worktree.branch or '').strip()
    return _TaskWorktreeBinding(
        current_root=primary_status.current_root,
        current_branch=current_branch,
        current_checkout_kind='primary' if primary_status.primary_is_current else 'linked',
        primary_root=primary_status.primary_worktree.path,
        primary_expected_branch=primary_status.expected_branch,
        primary_matches_expected=primary_status.primary_matches_expected,
        task_branch=task_branch,
        expected_task_worktree_path=build_default_task_worktree_path(
            primary_status.primary_worktree.path,
            task_branch,
        ).resolve(),
    )


def list_git_worktrees(root: Path) -> Tuple[WorktreeInfo, ...]:
    """Return parsed git worktree rows for one repository.

    Args:
        root (Path): Repository root used to run ``git worktree list``.

    Returns:
        Tuple[WorktreeInfo, ...]: Parsed worktree rows.

    Raises:
        RuntimeError: If Git cannot report worktree state.
    """
    result = run_command(
        ['git', 'worktree', 'list', '--porcelain'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'git worktree list --porcelain failed: {0}'.format(detail or 'unknown')
        raise RuntimeError(message)
    return _parse_worktree_list(str(result.stdout or ''))


def prune_git_worktrees(root: Path) -> None:
    """Prune stale Git worktree metadata for one repository.

    Args:
        root (Path): Repository root used to run ``git worktree prune``.

    Raises:
        RuntimeError: If Git cannot prune stale worktree metadata.
    """
    if not Path(root).is_dir():
        return
    result = run_command(
        ['git', 'worktree', 'prune'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode == 0:
        return
    detail = str(result.stderr or result.stdout or '').strip()
    if 'not a git repository' in detail.lower():
        return
    message = 'git worktree prune failed: {0}'.format(detail or 'unknown')
    raise RuntimeError(message)


def evaluate_primary_worktree_branch(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_branch: Optional[str] = None,
) -> PrimaryWorktreeStatus:
    """Return the primary-worktree branch status for one checkout.

    Args:
        root (Path): Repository root.
        current_root (Optional[Path]): Current checkout root when evaluating from a linked worktree.
        expected_branch (Optional[str]): Explicit expected primary branch override.

    Returns:
        PrimaryWorktreeStatus: Evaluated primary-worktree branch status.

    Raises:
        RuntimeError: If the expected branch is invalid or the primary dirty state cannot be resolved.
    """
    expected = (
        normalize_branch_name(expected_branch) if expected_branch else primary_integration_branch()
    )
    if not expected:
        raise RuntimeError('Expected primary branch resolved to empty.')
    resolved_current_root = (current_root or root).resolve()
    worktrees = list_git_worktrees(root)
    primary = _primary_worktree(worktrees)
    current = _find_worktree(worktrees, resolved_current_root) or _live_worktree_info(
        resolved_current_root
    )
    dirty = git_is_dirty(primary.path)
    if dirty is None:
        message = 'Unable to determine whether primary worktree is dirty: {0}'.format(
            primary.path.as_posix()
        )
        raise RuntimeError(message)
    return PrimaryWorktreeStatus(
        current_root=resolved_current_root,
        expected_branch=expected,
        primary_worktree=primary,
        current_worktree=current,
        primary_is_current=_same_path(primary.path, resolved_current_root),
        primary_is_dirty=bool(dirty),
        primary_matches_expected=primary.branch == expected,
    )


def repair_primary_worktree_branch(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_branch: Optional[str] = None,
) -> PrimaryWorktreeStatus:
    """Repair the primary worktree back to the expected integration branch.

    Args:
        root (Path): Repository root.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        expected_branch (Optional[str]): Explicit expected primary branch override.

    Returns:
        PrimaryWorktreeStatus: Re-evaluated status after the repair attempt.

    Raises:
        RuntimeError: If repair is blocked or Git cannot restore the expected branch.
    """
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_branch,
    )
    if status.primary_matches_expected:
        return status
    if status.primary_is_dirty:
        message = (
            'Primary worktree drifted from {0} to {1}, but it is dirty. '
            'Auto-repair is blocked to preserve uncommitted changes.'
        ).format(
            status.expected_branch,
            status.primary_worktree.branch or 'DETACHED',
        )
        raise RuntimeError(message)
    checkout_args = _repair_checkout_args(root, expected_branch=status.expected_branch)
    env = dict(os.environ)
    env[PRIMARY_WORKTREE_AUTOFIX_ENV] = '1'
    result = run_command(
        ['git', *checkout_args],
        cwd=status.primary_worktree.path,
        env=env,
        capture_output=True,
        encoding='utf-8',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to repair primary worktree {0} back to {1}: {2}'.format(
            status.primary_worktree.path.as_posix(),
            status.expected_branch,
            detail or 'unknown',
        )
        raise RuntimeError(message)
    repaired = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=status.expected_branch,
    )
    if not repaired.primary_matches_expected:
        message = 'Primary worktree repair completed but branch still resolved to {0}.'.format(
            repaired.primary_worktree.branch or 'DETACHED'
        )
        raise RuntimeError(message)
    return repaired


# ============================================================================
# Private Helpers
# ============================================================================


class _TaskWorktreeBinding(NamedTuple):
    """Resolved task-branch and worktree binding for one checkout context.

    Attributes:
        current_root (Path): Current checkout root where the command runs.
        current_branch (str): Branch currently checked out in the current checkout.
        current_checkout_kind (str): ``primary`` or ``linked`` checkout classification.
        primary_root (Path): Primary checkout root for the repository.
        primary_expected_branch (str): Canonical branch expected for the primary checkout.
        primary_matches_expected (bool): Whether the primary checkout currently matches expectation.
        task_branch (str): Canonical ``task/*`` branch for the task binding.
        expected_task_worktree_path (Path): Canonical sibling worktree path for the task branch.
    """

    current_root: Path
    current_branch: str
    current_checkout_kind: str
    primary_root: Path
    primary_expected_branch: str
    primary_matches_expected: bool
    task_branch: str
    expected_task_worktree_path: Path


def _repair_checkout_args(root: Path, *, expected_branch: str) -> list:
    """Return git checkout args that restore the expected branch.

    Args:
        root (Path): Repository root.
        expected_branch (str): Expected integration branch name.

    Returns:
        list: Git checkout arguments that restore the expected branch.
    """
    return build_integration_checkout_args(root, branch_name=expected_branch)


def _parse_worktree_list(payload: str) -> Tuple[WorktreeInfo, ...]:
    """Parse ``git worktree list --porcelain`` payload.

    Args:
        payload (str): Raw porcelain payload.

    Returns:
        Tuple[WorktreeInfo, ...]: Parsed worktree rows.
    """
    rows = []
    current: Optional[dict] = None
    for raw_line in str(payload or '').splitlines():
        line = str(raw_line or '').rstrip()
        if not line:
            if current is not None:
                rows.append(_build_worktree_info(current))
                current = None
            continue
        if line.startswith('worktree '):
            if current is not None:
                rows.append(_build_worktree_info(current))
            current = {'path': line[len('worktree ') :].strip()}
            continue
        if current is None:
            continue
        if ' ' in line:
            key, value = line.split(' ', 1)
            current[key.strip()] = value.strip()
            continue
        current[line] = True
    if current is not None:
        rows.append(_build_worktree_info(current))
    return tuple(rows)


def _build_worktree_info(payload: dict) -> WorktreeInfo:
    """Build one structured worktree row from parsed porcelain fields.

    Args:
        payload (dict): Parsed porcelain fields for one worktree row.

    Returns:
        WorktreeInfo: Structured worktree row.

    Raises:
        RuntimeError: If the payload omits the worktree path.
    """
    raw_path = str(payload.get('path', '') or '').strip()
    if not raw_path:
        raise RuntimeError('Malformed git worktree list output: missing worktree path.')
    path = Path(raw_path).resolve()
    branch_value = normalize_branch_name(payload.get('branch', ''))
    git_marker = path / '.git'
    raw_prunable = payload.get('prunable', '')
    prunable_reason = str(raw_prunable or '').strip() if raw_prunable is not True else ''
    return WorktreeInfo(
        path=path,
        head=str(payload.get('HEAD', '') or '').strip(),
        branch=branch_value,
        is_detached=bool(payload.get('detached')) or branch_value in {'', 'HEAD'},
        is_bare=bool(payload.get('bare')),
        is_primary=git_marker.is_dir(),
        is_prunable=bool(raw_prunable),
        prunable_reason=prunable_reason,
    )


def _primary_worktree(worktrees: Tuple[WorktreeInfo, ...]) -> WorktreeInfo:
    """Return the canonical primary worktree row.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Parsed worktree rows.

    Returns:
        WorktreeInfo: Primary worktree row.

    Raises:
        RuntimeError: If no worktree rows are available.
    """
    for worktree in worktrees:
        if worktree.is_primary:
            return worktree
    if worktrees:
        return worktrees[0]
    raise RuntimeError('git worktree list returned no worktrees.')


def _find_worktree(
    worktrees: Tuple[WorktreeInfo, ...],
    current_root: Path,
) -> Optional[WorktreeInfo]:
    """Return the worktree row for the current checkout root when present.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Parsed worktree rows.
        current_root (Path): Current checkout root.

    Returns:
        Optional[WorktreeInfo]: Matching worktree row, if present.
    """
    for worktree in worktrees:
        if _same_path(worktree.path, current_root):
            return worktree
    return None


def _live_worktree_info(root: Path) -> WorktreeInfo:
    """Build a best-effort worktree row from the live checkout root.

    Args:
        root (Path): Current checkout root.

    Returns:
        WorktreeInfo: Best-effort live worktree row.
    """
    branch = normalize_branch_name(git_head_branch(root))
    return WorktreeInfo(
        path=root.resolve(),
        head=str(git_head_sha(root) or '').strip(),
        branch='' if branch == 'HEAD' else branch,
        is_detached=branch in {'', 'HEAD'},
        is_bare=False,
        is_primary=(root / '.git').is_dir(),
        is_prunable=False,
        prunable_reason='',
    )


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location.

    Args:
        left (Path): First path.
        right (Path): Second path.

    Returns:
        bool: True when both paths resolve to the same location.
    """
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
