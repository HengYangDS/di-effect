"""Clean legacy artifacts from the repository root."""

import argparse
import shutil
from pathlib import Path
from typing import Iterable
from typing import List

from _script_utils import repo_root


LEGACY_PATTERNS = [
    '.benchmarks',
    '.coverage',
    '.coverage.*',
    '.hypothesis',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    'htmlcov',
    'test-reports',
    'allure-results',
    'allure-report',
]

TOOLS_PATTERNS = [
    'tools/bi/metabase-data',
    'tools/bi/superset_home',
    'tools/datahub/.datahub',
    'tools/dbt/target',
    'tools/dbt/.user.yml',
    'tools/dagster/dagster_home/.nux',
    'tools/dagster/dagster_home/.telemetry',
    'tools/dagster/dagster_home/artifacts',
    'tools/dagster/dagster_home/logs',
    'tools/dagster/dagster_home/storage',
]

VAR_PATTERNS = [
    'var/cache/hypothesis',
    'var/cache/mypy',
    'var/cache/pytest',
    'var/cache/ruff',
    'var/test-reports/pytest-temp',
]


def _expand_patterns(root: Path, patterns: Iterable[str]) -> List[Path]:
    targets: List[Path] = []
    seen = set()
    for pattern in patterns:
        if any(char in pattern for char in '*?['):
            matches = list(root.glob(pattern))
        else:
            candidate = root / pattern
            matches = [candidate] if candidate.exists() else []
        for path in matches:
            if path == root or not path.exists():
                continue
            if path in seen:
                continue
            seen.add(path)
            targets.append(path)
    return targets


def _remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Clean legacy artifacts.')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--include-var', action='store_true')
    parser.add_argument('--include-tools', action='store_true')
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    patterns = list(LEGACY_PATTERNS)
    if args.include_tools:
        patterns.extend(TOOLS_PATTERNS)
    if args.include_var:
        patterns.extend(VAR_PATTERNS)
    targets = _expand_patterns(root, patterns)

    if not targets:
        print('No artifacts found.')
        return 0

    if not args.apply:
        print('Dry-run (use --apply to remove):')
        for path in targets:
            print(f'- {path.relative_to(root)}')
        return 0

    for path in targets:
        _remove_path(path)
        print(f'Removed {path.relative_to(root)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
