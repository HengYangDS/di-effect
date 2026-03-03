"""Fail if non-canonical artifacts exist at repo root."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    offenders = _collect_root_artifacts(root)
    if offenders:
        emit_line('Non-canonical root artifacts detected:')
        for path in offenders:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Use var/ and RUN-51 to clean root artifacts.')
        return 1
    emit_line('Root artifact check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
