"""Fail if legacy artifact directories exist at repo root."""

import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._script_utils import repo_root  # noqa: E402


ROOT_ARTIFACTS = (
    '.benchmarks',
    '.pytest_cache',
    '.hypothesis',
    'test-reports',
    'allure-results',
    'allure-report',
)


def main() -> int:
    root = repo_root()
    offenders = [root / name for name in ROOT_ARTIFACTS if (root / name).exists()]
    if offenders:
        print('Legacy root artifacts detected:')
        for path in offenders:
            print(f'- {path.relative_to(root)}')
        print('Use var/ and RUN-51 to clean root artifacts.')
        return 1
    print('Root artifact check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
