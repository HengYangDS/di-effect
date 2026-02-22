"""Git helpers for policy gating."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import List
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_changed_files',
]

# ============================================================================
# Public API
# ============================================================================


def git_changed_files(root: Path, base: Optional[str], head: Optional[str]) -> Optional[List[str]]:
    if base:
        args = ['diff', '--name-only', '--ignore-cr-at-eol', base]
        if head:
            args.append(head)
        output = _run_git(root, args)
        if output is None:
            return None
        return [line.strip() for line in output.splitlines() if line.strip()]

    tracked = _run_git(root, ['diff', '--name-only', '--ignore-cr-at-eol'])
    if tracked is None:
        return None
    tracked_cached = _run_git(root, ['diff', '--name-only', '--ignore-cr-at-eol', '--cached'])
    if tracked_cached is None:
        return None
    untracked = _run_git(root, ['ls-files', '--others', '--exclude-standard'])
    if untracked is None:
        return None
    return [
        line.strip()
        for line in (tracked + '\n' + tracked_cached + '\n' + untracked).splitlines()
        if line.strip()
    ]


# ============================================================================
# Helpers
# ============================================================================


def _run_git(root: Path, args: List[str]) -> Optional[str]:
    """Run git."""
    result = subprocess.run(
        ['git', *args],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout
