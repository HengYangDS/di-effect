"""Git command helpers for repo scripts.

Responsibility: Provide read-only git queries for tooling and checks.
Usage: Call git_* helpers with a repository root path.
Boundary: Does not mutate git state or working tree.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.env import get_env
from di_effect_tooling.process.commands import run_command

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
    'resolve_remote_default_branch',
    'resolve_upstream',
]

# ============================================================================
# Types and Constants
# ============================================================================

_CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
_MANIFEST_CACHE: Tuple[str, Optional[float], Optional[List[str]]] = ('', None, None)
_GENERIC_DIFF_BASE_FALLBACK = ('HEAD~1', 'HEAD')

# ============================================================================
# Public API
# ============================================================================


def git_changed_files(
    root: Path,
    base: Optional[str],
    head: Optional[str],
    *,
    include_untracked: bool = True,
) -> Optional[List[str]]:
    """Return changed files between refs or working tree.

    Args:
        root (Path): Repository root.
        base (Optional[str]): Base git ref.
        head (Optional[str]): Head git ref.
        include_untracked (bool): Include untracked files when comparing working tree.

    Returns:
        Optional[List[str]]: Changed file paths or None on git failure.
    """
    if not base and not head:
        manifest_files = _load_manifest_changed_files(root)
        if manifest_files is not None:
            return list(manifest_files)
    if base:
        return _git_changed_between_refs(root, base=base, head=head)
    return _git_changed_working_tree(root, include_untracked=include_untracked)


def git_diff_files(
    root: Path,
    base: str,
    head: str,
    *,
    merge_base: bool = False,
    ignore_cr_at_eol: bool = True,
) -> Optional[List[str]]:
    """Return git diff file list between two refs.

    Args:
        root (Path): Repository root.
        base (str): Base git ref.
        head (str): Head git ref.
        merge_base (bool): Whether to use merge-base syntax.
        ignore_cr_at_eol (bool): Whether to ignore CR-at-EOL differences.

    Returns:
        Optional[List[str]]: Diff file list or None on git failure.
    """
    args = ['diff', '--name-only']
    if ignore_cr_at_eol:
        args.append('--ignore-cr-at-eol')
    if merge_base:
        args.append(f'{base}...{head}')
    else:
        args.extend([base, head])
    return _git_lines(root, args)


def git_head_branch(root: Path) -> Optional[str]:
    """Return the current branch name.

    Args:
        root (Path): Repository root.

    Returns:
        Optional[str]: Branch name or None on git failure.
    """
    return _git_output(root, ['rev-parse', '--abbrev-ref', 'HEAD'])


def git_head_sha(root: Path, *, short: bool = False) -> Optional[str]:
    """Return the current commit SHA.

    Args:
        root (Path): Repository root.
        short (bool): Whether to return the short SHA.

    Returns:
        Optional[str]: Commit SHA or None on git failure.
    """
    args = ['rev-parse', '--short', 'HEAD'] if short else ['rev-parse', 'HEAD']
    return _git_output(root, args)


def git_is_dirty(root: Path) -> Optional[bool]:
    """Return whether the working tree has uncommitted changes.

    Args:
        root (Path): Repository root.

    Returns:
        Optional[bool]: True if dirty, False if clean, or None on git failure.
    """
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
    """Return git ls-files results as absolute paths.

    Args:
        root (Path): Repository root.
        pathspecs (Sequence[str]): Pathspecs for git ls-files.
        include_untracked (bool): Whether to include untracked files.
        suffixes (Optional[Sequence[str]]): Optional suffix filter.

    Returns:
        Optional[List[Path]]: File paths or None on git failure.
    """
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
    """Return whether a git ref exists.

    Args:
        root (Path): Repository root.
        ref (str): Git ref to validate.

    Returns:
        bool: True when the ref exists.
    """
    result = run_command(
        ['git', 'rev-parse', '--verify', ref],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        errors='replace',
    )
    return result.returncode == 0


def resolve_upstream(root: Path, *, branch_name: Optional[str] = None) -> str:
    """Resolve git upstream ref for HEAD or one explicit branch.

    Args:
        root (Path): Repository root.
        branch_name (Optional[str]): Optional local branch name to inspect.

    Returns:
        str: Upstream ref when configured, or an empty string.
    """
    if branch_name:
        result = run_command(
            [
                'git',
                'for-each-ref',
                '--format=%(upstream:short)',
                'refs/heads/{0}'.format(branch_name),
            ],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
            errors='replace',
        )
    else:
        result = run_command(
            ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
            errors='replace',
        )
    if result.returncode != 0:
        return ''
    upstream = result.stdout.strip()
    return upstream or ''


def resolve_remote_default_branch(root: Path, remote: str = 'origin') -> Optional[str]:
    """Resolve the remote default branch ref.

    Args:
        root (Path): Repository root.
        remote (str): Remote name to inspect.

    Returns:
        Optional[str]: Remote default branch ref when configured.
    """
    result = run_command(
        ['git', 'symbolic-ref', '--quiet', '--short', 'refs/remotes/{0}/HEAD'.format(remote)],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    ref = result.stdout.strip()
    return ref or None


def resolve_diff_base(
    root: Path,
    base: Optional[str],
    *,
    use_upstream: bool = True,
    fallback: Optional[Sequence[str]] = None,
) -> str:
    """Resolve diff base ref with env and upstream fallbacks.

    Args:
        root (Path): Repository root.
        base (Optional[str]): Explicit base ref.
        use_upstream (bool): Whether to use upstream when available.
        fallback (Optional[Sequence[str]]): Ordered fallback refs.

    Returns:
        str: Resolved base ref.
    """
    preferred = _resolve_preferred_diff_base(root, base=base, use_upstream=use_upstream)
    if preferred is not None:
        return preferred
    return _resolve_fallback_diff_base(root, fallback=fallback)


def _resolve_preferred_diff_base(
    root: Path,
    *,
    base: Optional[str],
    use_upstream: bool,
) -> Optional[str]:
    """Return one preferred diff-base ref before generic fallback probing.

    Args:
        root (Path): Repository root.
        base (Optional[str]): Explicit base ref.
        use_upstream (bool): Whether upstream lookup is enabled.

    Returns:
        Optional[str]: Preferred diff-base ref when one resolves.
    """
    if base:
        return base
    env_base = get_env('DI_EFFECT_DIFF_BASE', default=None)
    if isinstance(env_base, str) and env_base:
        return env_base
    if use_upstream:
        upstream = resolve_upstream(root)
        if upstream:
            return upstream
    return resolve_remote_default_branch(root)


def _resolve_fallback_diff_base(root: Path, *, fallback: Optional[Sequence[str]]) -> str:
    """Return the first existing fallback diff-base ref.

    Args:
        root (Path): Repository root.
        fallback (Optional[Sequence[str]]): Ordered caller-provided fallback refs.

    Returns:
        str: First existing fallback diff-base ref, or ``HEAD``.
    """
    for candidate in _diff_base_candidates(fallback):
        if git_ref_exists(root, candidate):
            return candidate
    return 'HEAD'


def _diff_base_candidates(fallback: Optional[Sequence[str]]) -> Tuple[str, ...]:
    """Return ordered unique diff-base fallback candidates.

    Args:
        fallback (Optional[Sequence[str]]): Ordered caller-provided fallback refs.

    Returns:
        Tuple[str, ...]: Ordered unique fallback ref names.
    """
    if fallback is None:
        return _GENERIC_DIFF_BASE_FALLBACK
    seen = set()
    merged = []
    for candidate in [*fallback, *_GENERIC_DIFF_BASE_FALLBACK]:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        merged.append(candidate)
    return tuple(merged)


def _load_manifest_changed_files(root: Path) -> Optional[List[str]]:
    """Load changed-file scope from optional manifest env.

    Args:
        root (Path): Repository root.

    Returns:
        Optional[List[str]]: Ordered relative paths when manifest is available.
    """
    global _MANIFEST_CACHE  # noqa: PLW0603
    raw = str(os.environ.get(_CHANGED_FILES_MANIFEST_ENV, '') or '').strip()
    if not raw:
        return None
    candidate = Path(raw)
    manifest = candidate if candidate.is_absolute() else (root / candidate)
    try:
        stats = manifest.stat()
    except OSError:
        return None
    cache_path, cache_mtime, cache_items = _MANIFEST_CACHE
    if (
        cache_items is not None
        and cache_path == str(manifest)
        and cache_mtime is not None
        and float(cache_mtime) == float(stats.st_mtime)
    ):
        return list(cache_items)
    try:
        content = manifest.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    items: List[str] = []
    seen = set()
    for raw_line in content.splitlines():
        token = raw_line.strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        items.append(token)
    _MANIFEST_CACHE = (str(manifest), float(stats.st_mtime), list(items))
    return items


def _git_changed_between_refs(
    root: Path,
    *,
    base: str,
    head: Optional[str],
) -> Optional[List[str]]:
    """Return changed files between refs.

    Args:
        root (Path): Repository root.
        base (str): Base git ref.
        head (Optional[str]): Optional head git ref.

    Returns:
        Optional[List[str]]: Changed file list or None on git failure.
    """
    args = ['diff', '--name-only', '--ignore-cr-at-eol', base]
    if head:
        args.append(head)
    return _git_lines(root, args)


def _git_changed_working_tree(root: Path, *, include_untracked: bool) -> Optional[List[str]]:
    """Return changed files from working tree and index.

    Args:
        root (Path): Repository root.
        include_untracked (bool): Whether to include untracked files.

    Returns:
        Optional[List[str]]: Changed file list or None on git failure.
    """
    tracked = _git_lines(root, ['diff', '--name-only', '--ignore-cr-at-eol'])
    if tracked is None:
        return None
    tracked_cached = _git_lines(root, ['diff', '--name-only', '--ignore-cr-at-eol', '--cached'])
    if tracked_cached is None:
        return None
    untracked: List[str] = []
    if include_untracked:
        untracked_result = _git_lines(root, ['ls-files', '--others', '--exclude-standard'])
        if untracked_result is None:
            return None
        untracked = untracked_result
    return _unique_non_empty(tracked + tracked_cached + untracked)


def _unique_non_empty(items: Sequence[str]) -> List[str]:
    """Return ordered unique non-empty string list.

    Args:
        items (Sequence[str]): Candidate string items.

    Returns:
        List[str]: Ordered unique non-empty values.
    """
    ordered: List[str] = []
    seen = set()
    for raw in items:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return ordered


# ============================================================================
# Private Helpers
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
    """Run git.

    Args:
        root (Path): Repository root.
        args (List[str]): Git arguments.

    Returns:
        Optional[str]: Stdout when the command succeeds.
    """
    result = run_command(
        ['git', *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    output = result.stdout
    if isinstance(output, str):
        return output
    if isinstance(output, bytes):
        return output.decode('utf-8', errors='replace')
    return None
