"""Fail if legacy artifact directories exist at repo root."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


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
# Helpers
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
        print('Legacy root artifacts detected:')
        for path in offenders:
            print(f'- {path.relative_to(root)}')
        print('Use var/ and RUN-51 to clean root artifacts.')
        return 1
    print('Root artifact check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
