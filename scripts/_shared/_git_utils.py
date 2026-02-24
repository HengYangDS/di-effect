"""Git helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.env import get_env

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_changed_files',
    'git_diff_files',
    'git_head_branch',
    'git_head_sha',
    'git_is_dirty',
    'git_ls_files',
    'git_ref_exists',
    'resolve_diff_base',
    'resolve_upstream',
]

# ============================================================================
# Public API
# ============================================================================


def git_changed_files(root: Path, base: Optional[str], head: Optional[str]) -> Optional[List[str]]:
    if base:
        args = ['diff', '--name-only', '--ignore-cr-at-eol', base]
        if head:
            args.append(head)
        return _git_lines(root, args)

    tracked = _git_lines(root, ['diff', '--name-only', '--ignore-cr-at-eol'])
    if tracked is None:
        return None
    tracked_cached = _git_lines(root, ['diff', '--name-only', '--ignore-cr-at-eol', '--cached'])
    if tracked_cached is None:
        return None
    untracked = _git_lines(root, ['ls-files', '--others', '--exclude-standard'])
    if untracked is None:
        return None
    return [line.strip() for line in (tracked + tracked_cached + untracked) if line.strip()]


def git_diff_files(
    root: Path,
    base: str,
    head: str,
    *,
    merge_base: bool = False,
    ignore_cr_at_eol: bool = True,
) -> Optional[List[str]]:
    """Return git diff file list between two refs."""
    args = ['diff', '--name-only']
    if ignore_cr_at_eol:
        args.append('--ignore-cr-at-eol')
    if merge_base:
        args.append(f'{base}...{head}')
    else:
        args.extend([base, head])
    return _git_lines(root, args)


def git_head_branch(root: Path) -> Optional[str]:
    """Return the current branch name."""
    return _git_output(root, ['rev-parse', '--abbrev-ref', 'HEAD'])


def git_head_sha(root: Path, *, short: bool = False) -> Optional[str]:
    """Return the current commit SHA."""
    args = ['rev-parse', '--short', 'HEAD'] if short else ['rev-parse', 'HEAD']
    return _git_output(root, args)


def git_is_dirty(root: Path) -> Optional[bool]:
    """Return whether the working tree has uncommitted changes."""
    output = _run_git(root, ['status', '--porcelain'])
    if output is None:
        return None
    return bool(output.strip())


def git_ls_files(
    root: Path,
    pathspecs: Sequence[str],
    *,
    include_untracked: bool = False,
    suffixes: Optional[Sequence[str]] = ('.py',),
) -> Optional[List[Path]]:
    """Return git ls-files results as absolute paths."""
    tracked = _git_lines(root, ['ls-files', '--', *pathspecs])
    if tracked is None:
        return None
    entries = list(tracked)
    if include_untracked:
        untracked = _git_lines(
            root,
            ['ls-files', '--others', '--exclude-standard', '--', *pathspecs],
        )
        if untracked is None:
            return None
        entries.extend(untracked)
    filtered: List[str] = []
    seen = set()
    for entry in entries:
        if not entry or entry in seen:
            continue
        if suffixes is not None and not any(entry.endswith(sfx) for sfx in suffixes):
            continue
        seen.add(entry)
        filtered.append(entry)
    return [root / entry for entry in filtered]


def git_ref_exists(root: Path, ref: str) -> bool:
    """Return whether a git ref exists."""
    result = subprocess.run(
        ['git', 'rev-parse', '--verify', ref],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors='replace',
    )
    return result.returncode == 0


def resolve_upstream(root: Path) -> Optional[str]:
    """Resolve git upstream ref."""
    result = subprocess.run(
        ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    upstream = result.stdout.strip()
    return upstream or None


def resolve_diff_base(
    root: Path,
    base: Optional[str],
    *,
    use_upstream: bool = True,
    fallback: Optional[Sequence[str]] = None,
) -> str:
    """Resolve diff base ref with env and upstream fallbacks."""
    if base:
        return base
    env_base = get_env('DI_EFFECT_DIFF_BASE', default=None)
    if env_base:
        return env_base
    if use_upstream:
        upstream = resolve_upstream(root)
        if upstream:
            return upstream
    candidates: Iterable[str] = fallback or (
        'origin/master',
        'origin/main',
        'master',
        'main',
        'HEAD~1',
        'HEAD',
    )
    for candidate in candidates:
        if git_ref_exists(root, candidate):
            return candidate
    return 'HEAD'


# ============================================================================
# Helpers
# ============================================================================


def _git_output(root: Path, args: List[str]) -> Optional[str]:
    output = _run_git(root, args)
    if output is None:
        return None
    output = output.strip()
    return output or None


def _git_lines(root: Path, args: List[str]) -> Optional[List[str]]:
    output = _run_git(root, args)
    if output is None:
        return None
    return [line.strip() for line in output.splitlines() if line.strip()]


def _run_git(root: Path, args: List[str]) -> Optional[str]:
    """Run git."""
    result = subprocess.run(
        ['git', *args],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    return result.stdout
