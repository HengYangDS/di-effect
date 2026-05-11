"""Private pre-commit git-scope helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional

from _hook.repo.loading import _load_tooling_commands_module

# ============================================================================
# Private Helpers
# ============================================================================


def _decode_diff_names(result: subprocess.CompletedProcess) -> List[str]:
    """Decode one NUL-delimited git diff name payload."""
    paths = [payload for payload in bytes(result.stdout or b'').split(b'\0') if payload]
    decoder = _load_tooling_commands_module().decode_external_text
    return [decoder(payload) for payload in paths]


def _staged_files(
    *,
    run_command: Callable[..., subprocess.CompletedProcess],
) -> List[str]:
    """Return staged file paths from the git index."""
    result = run_command(
        ['git', 'diff', '--cached', '--name-only', '-z', '--diff-filter=ACDMR'],
        check=True,
    )
    return _decode_diff_names(result)


def _unstaged_files(
    repo_root: Path,
    *,
    run_command: Callable[..., subprocess.CompletedProcess],
) -> List[str]:
    """Return unstaged file paths from the working tree."""
    result = run_command(
        ['git', 'diff', '--name-only', '-z'],
        cwd=repo_root,
        check=True,
    )
    return _decode_diff_names(result)


def _read_index(
    path: str,
    *,
    run_command: Callable[..., subprocess.CompletedProcess],
) -> Optional[bytes]:
    """Return staged file contents from the git index."""
    result = run_command(['git', 'show', f':{path}'])
    if result.returncode != 0:
        return None
    return bytes(result.stdout or b'')
