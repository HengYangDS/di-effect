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

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.layout import DATA_PACKAGE
from di_effect_tooling.repo.packages import iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


_TOKEN_MAP = {
    'core': CORE_PACKAGE,
    'compat': COMPAT_PACKAGE,
    'stdlib': 'di-effect-stdlib',
    'fp': 'di-effect-fp',
    'data': DATA_PACKAGE,
    'validators': 'di-effect-validators',
    'perf': 'di-effect-perf',
    'async': 'di-effect-async',
    'test': 'di-effect-test',
    'cli': CLI_PACKAGE,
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
    'tooling': 'di-effect-tooling',
}

_FOUNDATION_ALLOWED = {
    COMPAT_PACKAGE: set(),
    CORE_PACKAGE: {COMPAT_PACKAGE},
    'di-effect-stdlib': {CORE_PACKAGE, COMPAT_PACKAGE},
}

_CORE_FORBIDDEN_DEPS = {
    'attrs',
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_pyproject_paths(root: Path) -> Iterable[Path]:
    """Iterate pyproject paths."""
    return iter_package_pyprojects(root)


def _plan_path(root: Path) -> Path:
    """Return plan path."""
    split_path = (
        root
        / 'docs'
        / 'ssot'
        / 'planning'
        / '00'
        / '01_ECOSYSTEM_PLAN'
        / '09_9_EXTENSION_PANORAMA_FULL_ECOSYSTEM.md'
    )
    if split_path.exists():
        return split_path
    plan_path = root / 'docs' / 'ssot' / 'planning' / '00' / '01_ECOSYSTEM_PLAN.md'
    if not plan_path.exists():
        raise FileNotFoundError(f'Plan document not found: {plan_path}')
    return plan_path


def _is_table_separator(line: str) -> bool:
    """Return whether table separator."""
    stripped = line.strip()
    if not stripped.startswith('|'):
        return False
    columns = [col.strip() for col in stripped.strip('|').split('|')]
    if not columns:
        return False
    for col in columns:
        if not col:
            return False
        if any(ch not in '-:' for ch in col):
            return False
    return True


def _iter_dependency_rows(lines: List[str]) -> Iterable[tuple]:
    """Yield dependency table rows with package/dependency column indexes."""
    idx = 0
    total = len(lines)
    while idx < total:
        line = lines[idx].strip()
        if not line.startswith('|'):
            idx += 1
            continue
        header_cols = [col.strip().lower() for col in line.strip('|').split('|')]
        if (
            'package' not in header_cols
            or 'dependencies' not in header_cols
            or idx + 1 >= total
            or not _is_table_separator(lines[idx + 1])
        ):
            idx += 1
            continue
        package_idx = header_cols.index('package')
        dependency_idx = header_cols.index('dependencies')
        idx += 2
        while idx < total:
            row = lines[idx].strip()
            if not row.startswith('|'):
                break
            if _is_table_separator(row):
                idx += 1
                continue
            yield row, package_idx, dependency_idx
            idx += 1
        continue


def _map_dependency_tokens(tokens: List[str], plan_path: Path) -> Set[str]:
    """Map dependency tokens."""
    deps: Set[str] = set()
    for token in tokens:
        mapped = _TOKEN_MAP.get(token)
        if mapped is None:
            raise ValueError(f'Unknown dependency token "{token}" in {plan_path}')
        deps.add(mapped)
    return deps


def _parse_dependency_row(
    line: str,
    package_idx: int,
    dependency_idx: int,
    plan_path: Path,
) -> Optional[tuple]:
    """Parse dependency row."""
    columns = [col.strip() for col in line.strip('|').split('|')]
    if len(columns) <= max(package_idx, dependency_idx):
        return None
    package = columns[package_idx].strip().lower()
    if not package.startswith('di-effect-') or package == CORE_PACKAGE:
        return None
    dependency_cell = columns[dependency_idx].strip().lower()
    if not dependency_cell or dependency_cell in {'-', '—', 'n/a'}:
        dependency_tokens = []
    else:
        dependency_tokens = [token.strip() for token in dependency_cell.split(',') if token.strip()]
    return package, _map_dependency_tokens(dependency_tokens, plan_path)


def _parse_plan_dependencies(root: Path) -> Dict[str, Set[str]]:
    """Parse plan dependencies."""
    plan_path = _plan_path(root)
    lines = read_text(plan_path, encoding='utf-8').splitlines()
    allowed: Dict[str, Set[str]] = {}

    for line, package_idx, dependency_idx in _iter_dependency_rows(lines):
        parsed = _parse_dependency_row(line, package_idx, dependency_idx, plan_path)
        if parsed is None:
            continue
        package, deps = parsed
        allowed[package] = deps

    for package, deps in _FOUNDATION_ALLOWED.items():
        allowed.setdefault(package, set()).update(deps)

    return allowed


def _collect_dependency_names(project: Dict[str, object]) -> Set[str]:
    """Collect dependency names."""
    deps = list(project.get('dependencies', []) or [])
    optional = project.get('optional-dependencies', {}) or {}
    for entries in optional.values():
        deps.extend(entries or [])

    names: Set[str] = set()
    for req in deps:
        name = parse_requirement_name(req)
        if not name:
            continue
        names.add(name)
    return names


def _collect_internal_dependencies(project: Dict[str, object]) -> Set[str]:
    """Collect internal dependencies."""
    names = _collect_dependency_names(project)
    return {name for name in names if name.startswith('di-effect-')}


def _core_forbidden_dependencies(project: Dict[str, object]) -> List[str]:
    """Core forbidden dependencies."""
    deps = _collect_dependency_names(project)
    return sorted(name for name in deps if name in _CORE_FORBIDDEN_DEPS)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    allowed_map = _parse_plan_dependencies(root)

    violations: List[str] = []
    policy_violations: List[str] = []
    missing: List[str] = []

    for pyproject in _iter_pyproject_paths(root):
        data = load_pyproject(pyproject)
        project = data.get('project', {})
        package_name = project.get('name')
        if not package_name:
            continue
        internal = _collect_internal_dependencies(project)
        internal.discard(package_name)

        if package_name == CORE_PACKAGE:
            forbidden = _core_forbidden_dependencies(project)
            if forbidden:
                policy_violations.append(
                    f'{package_name}: forbidden dependency {forbidden} (use di-effect-compat.attrs)'
                )

        if package_name not in allowed_map:
            missing.append(package_name)
            continue

        allowed = allowed_map[package_name]
        extra = sorted(dep for dep in internal if dep not in allowed)
        if extra:
            violations.append(
                f'{package_name}: unexpected internal deps {extra} (allowed {sorted(allowed)})'
            )

    if policy_violations:
        emit_line('ERROR: Core dependency policy violations detected:', file=sys.stderr)
        for line in policy_violations:
            emit_line(f'- {line}', file=sys.stderr)
        return 1

    if missing:
        missing_sorted = ', '.join(sorted(missing))
        emit_line(
            f'ERROR: Missing packages in SSOT plan mapping: {missing_sorted}', file=sys.stderr
        )
        return 1

    if violations:
        emit_line('ERROR: Internal dependency violations detected:', file=sys.stderr)
        for line in violations:
            emit_line(f'- {line}', file=sys.stderr)
        return 1

    emit_line('Tier dependency check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
