"""Real-file regression coverage for tracked non-test Python export shells."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List

from di_effect_tooling.git.commands.files import git_ls_files

# ============================================================================
# Test Data
# ============================================================================

_EMPTY_ALL_PATTERN = re.compile(r'__all__\s*=\s*\[\s*\]')

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the current repository root."""
    return Path(__file__).resolve().parents[4]


def _tracked_non_test_python_files(root: Path) -> List[Path]:
    """Return tracked non-test Python files in stable order."""
    paths = git_ls_files(root, ['.'], include_untracked=False, suffixes=('.py',)) or []
    return sorted(
        [
            rel_path
            for path in paths
            for rel_path in (path.relative_to(root),)
            if path.is_file() and (not rel_path.parts or rel_path.parts[0] != 'tests')
        ],
        key=lambda item: item.as_posix(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_tracked_non_test_python_files_avoid_empty_all_shells() -> None:
    root = _repo_root()
    offenders = [
        path.as_posix()
        for path in _tracked_non_test_python_files(root)
        if _EMPTY_ALL_PATTERN.search((root / path).read_text(encoding='utf-8'))
    ]

    assert offenders == []
