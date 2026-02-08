"""Clean legacy artifacts from the repository root."""

import argparse
import shutil
import sys
from pathlib import Path
from typing import Iterable
from typing import List

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import repo_root
from scripts._shared._artifact_policy import TOOLS_STATE_PATTERNS


LEGACY_PATTERNS = [
    '.benchmarks',
    '.coverage',
    '.coverage.*',
    'coverage.xml',
    'junit.xml',
    '.hypothesis',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'venv',
    '__pycache__',
    'benchmarks/**/__pycache__',
    'examples/**/__pycache__',
    'packages/**/__pycache__',
    'scripts/**/__pycache__',
    'tests/**/__pycache__',
    'tools/**/__pycache__',
    'htmlcov',
    'test-reports',
    'allure-results',
    'allure-report',
]

TOOLS_PATTERNS = ['var/tools', *TOOLS_STATE_PATTERNS]

VAR_PATTERNS = [
    'var/artifacts',
    'var/benchmarks',
    'var/cache',
    'var/data',
    'var/evidence',
    'var/reports',
    'var/tools',
    'var/tmp',
    'var/venvs',
]

VAR_LEGACY_PATTERNS = [
    'var/.tox',
    'var/airflow',
    'var/airflow-artifacts',
    'var/e2e-artifacts*',
    'var/pip-wheels',
    'var/reports/benchmarks',
    'var/test-reports',
    'var/*.duckdb',
    'var/*.html',
    'var/*.js',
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
        patterns.extend(VAR_LEGACY_PATTERNS)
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
