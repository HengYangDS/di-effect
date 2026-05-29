"""Git file enumeration helpers.

Responsibility: provide read-only git file listings and file diffs.
Usage: import from ``di_effect_tooling.git.commands.files``.
Boundary: file-list queries only; no ref-resolution or diff-base policy.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Public API
# ============================================================================


def git_diff_files(
    root: Path,
    base: str,
    head: str,
    *,
    merge_base: bool = False,
    ignore_cr_at_eol: bool = True,
) -> list[str] | None:
    """Return git diff file list between two refs."""
    args = ['diff', '--name-only']
    if ignore_cr_at_eol:
        args.append('--ignore-cr-at-eol')
    if merge_base:
        args.append(f'{base}...{head}')
    else:
        args.extend([base, head])
    return _git_lines(root, args)


def git_diff_text(root: Path, args: Sequence[str]) -> str | None:
    """Return raw git diff text for read-only validation."""
    return _git_output(root, ['diff', *args])


def git_show_text(root: Path, ref: str, path: str) -> str | None:
    """Return one tracked file's text at a git ref."""
    return _git_output(root, ['show', f'{ref}:{path}'])


def git_ls_files(
    root: Path,
    pathspecs: Sequence[str],
    *,
    include_untracked: bool = False,
    suffixes: Sequence[str] | None = ('.py',),
) -> list[Path] | None:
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
    filtered: list[str] = []
    seen = set()
    for entry in entries:
        if not entry or entry in seen:
            continue
        if suffixes is not None and not any(entry.endswith(suffix) for suffix in suffixes):
            continue
        seen.add(entry)
        filtered.append(entry)
    return [root / entry for entry in filtered]


def git_untracked_files(
    root: Path,
    pathspecs: Sequence[str],
    *,
    suffixes: Sequence[str] | None = None,
) -> list[Path] | None:
    """Return untracked git-visible files under pathspecs."""
    entries = _git_lines(root, ['ls-files', '--others', '--exclude-standard', '--', *pathspecs])
    if entries is None:
        return None
    filtered: list[str] = []
    seen = set()
    for entry in entries:
        if not entry or entry in seen:
            continue
        if suffixes is not None and not any(entry.endswith(suffix) for suffix in suffixes):
            continue
        seen.add(entry)
        filtered.append(entry)
    return [root / entry for entry in filtered]


# ============================================================================
# Private Helpers
# ============================================================================


def _git_output(root: Path, args: list[str]) -> str | None:
    result = run_command(
        ['git', *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if not command_ok(result):
        return None
    return command_stdout(result)


def _git_lines(root: Path, args: list[str]) -> list[str] | None:
    output = _git_output(root, args)
    if output is None:
        return None
    return [line.strip() for line in output.splitlines() if line.strip()]
