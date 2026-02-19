"""Validate internal package dependencies against the SSOT ecosystem plan."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import parse_requirement_name
from scripts._shared._script_utils import repo_root
from scripts._shared._toml import tomllib

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


_TOKEN_MAP = {
    'core': 'di-effect-core',
    'compat': 'di-effect-compat',
    'stdlib': 'di-effect-stdlib',
    'fp': 'di-effect-fp',
    'data': 'di-effect-data',
    'validators': 'di-effect-validators',
    'perf': 'di-effect-perf',
    'async': 'di-effect-async',
    'test': 'di-effect-test',
    'cli': 'di-effect-cli',
    'text': 'di-effect-text',
    'security': 'di-effect-security',
    'serialization': 'di-effect-serialization',
    'system': 'di-effect-system',
    'collections': 'di-effect-collections',
    'web': 'di-effect-web',
    'db': 'di-effect-db',
    'cloud': 'di-effect-cloud',
    'stream': 'di-effect-stream',
    'distributed': 'di-effect-distributed',
    'dataframe': 'di-effect-dataframe',
    'reactive': 'di-effect-reactive',
    'observability': 'di-effect-observability',
    'events': 'di-effect-events',
    'saga': 'di-effect-saga',
    'orchestration': 'di-effect-orchestration',
    'dataeng': 'di-effect-dataeng',
    'governance': 'di-effect-governance',
    'ai': 'di-effect-ai',
    'api': 'di-effect-api',
}

_FOUNDATION_ALLOWED = {
    'di-effect-compat': set(),
    'di-effect-core': {'di-effect-compat'},
    'di-effect-stdlib': {'di-effect-core', 'di-effect-compat'},
}
MIN_DEP_COLUMNS = 2

# ============================================================================
# Helpers
# ============================================================================


def iter_pyproject_paths(root: Path) -> Iterable[Path]:
    packages_dir = root / 'packages'
    for package_dir in sorted(packages_dir.iterdir()):
        if not package_dir.is_dir():
            continue
        candidate = package_dir / 'pyproject.toml'
        if candidate.exists():
            yield candidate


def load_toml(path: Path) -> dict:
    with path.open('rb') as handle:
        return tomllib.load(handle)


def _plan_path(root: Path) -> Path:
    """Internal helper for plan path."""
    plan_path = root / 'docs' / 'ssot' / 'planning' / '00' / '01_ECOSYSTEM_PLAN.md'
    if not plan_path.exists():
        raise FileNotFoundError(f'Plan document not found: {plan_path}')
    return plan_path


def _iter_dependency_rows(lines: List[str]) -> Iterable[str]:
    """Internal helper for iter dependency rows."""
    in_dep_table = False
    for line in lines:
        stripped = line.strip()
        if '| Package | Dependencies |' in stripped:
            in_dep_table = True
            continue
        if not stripped.startswith('|'):
            in_dep_table = False
            continue
        if not in_dep_table:
            continue
        if stripped.startswith('| ---'):
            continue
        if stripped.startswith('| di-effect-'):
            yield stripped


def _map_dependency_tokens(tokens: List[str], plan_path: Path) -> Set[str]:
    """Internal helper for map dependency tokens."""
    deps: Set[str] = set()
    for token in tokens:
        mapped = _TOKEN_MAP.get(token)
        if mapped is None:
            raise ValueError(f'Unknown dependency token "{token}" in {plan_path}')
        deps.add(mapped)
    return deps


def _parse_dependency_row(line: str, plan_path: Path) -> Optional[tuple]:
    """Parse dependency row."""
    columns = [col.strip() for col in line.strip('|').split('|')]
    if len(columns) < MIN_DEP_COLUMNS:
        return None
    package = columns[0]
    if package == 'di-effect-core':
        return None
    dependency_tokens = [token.strip() for token in columns[1].split(',') if token.strip()]
    return package, _map_dependency_tokens(dependency_tokens, plan_path)


def parse_plan_dependencies(root: Path) -> Dict[str, Set[str]]:
    plan_path = _plan_path(root)
    lines = plan_path.read_text(encoding='utf-8').splitlines()
    allowed: Dict[str, Set[str]] = {}

    for line in _iter_dependency_rows(lines):
        parsed = _parse_dependency_row(line, plan_path)
        if parsed is None:
            continue
        package, deps = parsed
        allowed[package] = deps

    for package, deps in _FOUNDATION_ALLOWED.items():
        allowed.setdefault(package, set()).update(deps)

    return allowed


def collect_internal_dependencies(pyproject: Path) -> Set[str]:
    data = load_toml(pyproject)
    project = data.get('project', {})
    deps = list(project.get('dependencies', []) or [])
    optional = project.get('optional-dependencies', {}) or {}
    for entries in optional.values():
        deps.extend(entries or [])

    internal: Set[str] = set()
    for req in deps:
        name = parse_requirement_name(req)
        if not name:
            continue
        if name.startswith('di-effect-'):
            internal.add(name)
    return internal


def main() -> int:
    root = repo_root()
    allowed_map = parse_plan_dependencies(root)

    violations: List[str] = []
    missing: List[str] = []

    for pyproject in iter_pyproject_paths(root):
        data = load_toml(pyproject)
        project = data.get('project', {})
        package_name = project.get('name')
        if not package_name:
            continue
        internal = collect_internal_dependencies(pyproject)
        internal.discard(package_name)

        if package_name not in allowed_map:
            missing.append(package_name)
            continue

        allowed = allowed_map[package_name]
        extra = sorted(dep for dep in internal if dep not in allowed)
        if extra:
            violations.append(
                f'{package_name}: unexpected internal deps {extra} (allowed {sorted(allowed)})'
            )

    if missing:
        missing_sorted = ', '.join(sorted(missing))
        print(f'ERROR: Missing packages in SSOT plan mapping: {missing_sorted}', file=sys.stderr)
        return 1

    if violations:
        print('ERROR: Internal dependency violations detected:', file=sys.stderr)
        for line in violations:
            print(f'- {line}', file=sys.stderr)
        return 1

    print('Tier dependency check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
