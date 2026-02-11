"""Git helpers for policy gating."""

import subprocess
from pathlib import Path
from typing import List
from typing import Optional


def _run_git(root: Path, args: List[str]) -> Optional[str]:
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


def git_changed_files(root: Path, base: Optional[str], head: Optional[str]) -> Optional[List[str]]:
    if base:
        args = ['diff', '--name-only', base]
        if head:
            args.append(head)
        output = _run_git(root, args)
        if output is None:
            return None
        return [line.strip() for line in output.splitlines() if line.strip()]

    output = _run_git(root, ['status', '--porcelain'])
    if output is None:
        return None
    files: List[str] = []
    for line in output.splitlines():
        if not line:
            continue
        candidate = line[3:].strip()
        if candidate:
            files.append(candidate)
    return files


__all__ = [
    'git_changed_files',
]
