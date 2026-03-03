"""Fail if non-canonical artifacts exist at repo root."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ROOT_ARTIFACTS = (
    '.benchmarks',
    '.pytest_cache',
    '.hypothesis',
    '.mypy_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'venv',
    '__pycache__',
    '.coverage',
    'coverage.xml',
    'coverage.json',
    'htmlcov',
    'junit.xml',
    'benchmarks',
    'test-reports',
    'allure-results',
    'allure-report',
)
ROOT_GLOBS = ('.coverage.*',)
ROOT_SQLITE_GLOBS = (
    '*.db',
    '*.db-shm',
    '*.db-wal',
    '*.db-journal',
)
ROOT_MEMORY_PLACEHOLDER_GLOBS = ('*MEMORY_DB_PATH*',)

# ============================================================================
# Helpers
# ============================================================================


def _collect_root_artifacts(root: Path) -> List[Path]:
    """Collect root artifacts and root-level state-file pollution."""
    patterns = (
        list(ROOT_ARTIFACTS)
        + list(ROOT_GLOBS)
        + list(ROOT_SQLITE_GLOBS)
        + list(ROOT_MEMORY_PLACEHOLDER_GLOBS)
    )
    return iter_paths_by_root_glob(root, patterns)


def _is_locked_memory_placeholder(path: Path) -> bool:
    """Return True when a MEMORY_DB_PATH root artifact is actively locked."""
    if 'MEMORY_DB_PATH' not in path.name:
        return False
    if os.name != 'nt':
        return False
    try:
        with path.open('rb+'):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


def _split_offenders(offenders: List[Path]) -> Tuple[List[Path], List[Path]]:
    """Split root offenders into hard failures and deferred locked placeholders."""
    hard_fail: List[Path] = []
    deferred: List[Path] = []
    for path in offenders:
        if _is_locked_memory_placeholder(path):
            deferred.append(path)
            continue
        hard_fail.append(path)
    return hard_fail, deferred


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    offenders = _collect_root_artifacts(root)
    hard_fail, deferred = _split_offenders(offenders)
    if hard_fail:
        emit_line('Non-canonical root artifacts detected:')
        for path in hard_fail:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Use var/ and RUN-51 to clean root artifacts.')
        return 1
    if deferred:
        emit_line('Locked memory placeholder root artifacts detected (deferred cleanup):')
        for path in deferred:
            emit_line(f'- {path.relative_to(root)}')
        emit_line(
            'Deferred while locked by another process; rerun cleanup when handles are released.'
        )
        return 0
    emit_line('Root artifact check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
