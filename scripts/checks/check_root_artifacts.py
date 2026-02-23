"""Fail if legacy artifact directories exist at repo root."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root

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

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    offenders = [root / name for name in ROOT_ARTIFACTS if (root / name).exists()]
    for pattern in ROOT_GLOBS:
        offenders.extend(root.glob(pattern))
    seen = set()
    unique_offenders = []
    for path in offenders:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique_offenders.append(path)
    offenders = unique_offenders
    if offenders:
        emit_line('Legacy root artifacts detected:')
        for path in offenders:
            emit_line(f'- {path.relative_to(root)}')
        emit_line('Use var/ and RUN-51 to clean root artifacts.')
        return 1
    emit_line('Root artifact check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
