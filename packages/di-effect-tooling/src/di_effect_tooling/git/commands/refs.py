"""Git ref and branch helpers.

Responsibility: provide read-only git queries about refs, branches, and remotes.
Usage: import from ``di_effect_tooling.git.commands.refs``.
Boundary: ref inspection only; no changed-file policy or manifest scope logic.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Public API
# ============================================================================


def git_head_branch(root: Path) -> str | None:
    """Return the current branch name."""
    return _git_output(root, ['rev-parse', '--abbrev-ref', 'HEAD'])


def git_head_sha(root: Path, *, short: bool = False) -> str | None:
    """Return the current commit SHA."""
    args = ['rev-parse', '--short', 'HEAD'] if short else ['rev-parse', 'HEAD']
    return _git_output(root, args)


def git_is_dirty(root: Path) -> bool | None:
    """Return whether the working tree has uncommitted changes."""
    output = _run_git(root, ['status', '--porcelain'])
    if output is None:
        return None
    return bool(output.strip())


def git_ref_exists(root: Path, ref: str) -> bool:
    """Return whether a git ref exists."""
    result = run_command(
        ['git', 'rev-parse', '--verify', ref],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    return command_ok(result)


def resolve_upstream(root: Path, *, branch_name: str | None = None) -> str:
    """Resolve git upstream ref for HEAD or one explicit branch."""
    if branch_name:
        result = run_command(
            [
                'git',
                'for-each-ref',
                '--format=%(upstream:short)',
                f'refs/heads/{branch_name}',
            ],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
        )
    else:
        result = run_command(
            ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
        )
    if not command_ok(result):
        return ''
    upstream = command_stdout(result).strip()
    return upstream or ''


def resolve_remote_default_branch(root: Path, remote: str = 'origin') -> str | None:
    """Resolve the remote default branch ref."""
    result = run_command(
        ['git', 'symbolic-ref', '--quiet', '--short', f'refs/remotes/{remote}/HEAD'],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if not command_ok(result):
        return None
    ref = command_stdout(result).strip()
    return ref or None


# ============================================================================
# Private Helpers
# ============================================================================


def _git_output(root: Path, args: list[str]) -> str | None:
    output = _run_git(root, args)
    if output is None:
        return None
    stripped = output.strip()
    return stripped or None


def _run_git(root: Path, args: list[str]) -> str | None:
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
