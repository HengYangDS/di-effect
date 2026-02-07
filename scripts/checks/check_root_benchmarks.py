"""Fail if a legacy .benchmarks directory exists at repo root."""

import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._script_utils import repo_root  # noqa: E402


def main() -> int:
    root = repo_root()
    legacy = root / '.benchmarks'
    if legacy.exists():
        print('Legacy benchmark storage detected at repo root:')
        print(f'- {legacy.relative_to(root)}')
        print('Use var/benchmarks and re-run RUN-51 to clean root artifacts.')
        return 1
    print('Root .benchmarks check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
