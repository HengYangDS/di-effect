"""Validate internal package dependencies against assembly dependency contracts."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES,
)
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS,
)
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.packages import iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _iter_pyproject_paths(root: Path) -> Iterable[Path]:
    """Iterate package pyproject paths."""
    return iter_package_pyprojects(root)


def _allowed_dependency_map() -> Dict[str, Set[str]]:
    """Return assembly -> allowed internal dependency names."""
    return {
        assembly: set(dependencies)
        for assembly, dependencies in ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES.items()
    }


def _collect_dependency_names(project: Dict[str, object]) -> Set[str]:
    """Collect declared dependency names from project metadata."""
    dependencies = list(project.get('dependencies', []) or [])
    optional = project.get('optional-dependencies', {}) or {}
    for entries in optional.values():
        dependencies.extend(entries or [])

    names: Set[str] = set()
    for requirement in dependencies:
        name = parse_requirement_name(requirement)
        if not name:
            continue
        names.add(name)
    return names


def _collect_internal_dependencies(project: Dict[str, object]) -> Set[str]:
    """Collect declared internal package dependencies."""
    return {name for name in _collect_dependency_names(project) if name.startswith('di-effect-')}


def _core_forbidden_dependencies(project: Dict[str, object]) -> List[str]:
    """Return forbidden external dependencies used by di-effect-core."""
    forbidden = set(ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS)
    names = _collect_dependency_names(project)
    return sorted(name for name in names if name in forbidden)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    allowed_map = _allowed_dependency_map()
    seen_packages = set()

    dependency_violations: List[str] = []
    policy_violations: List[str] = []
    missing_contracts: List[str] = []

    for pyproject in _iter_pyproject_paths(root):
        data = load_pyproject(pyproject)
        project = data.get('project', {})
        package_name = project.get('name')
        if not package_name:
            continue
        seen_packages.add(package_name)

        internal = _collect_internal_dependencies(project)
        internal.discard(package_name)

        if package_name == CORE_PACKAGE:
            forbidden = _core_forbidden_dependencies(project)
            if forbidden:
                policy_violations.append(
                    f'{package_name}: forbidden dependency {forbidden} (use di-effect-compat.attrs)'
                )

        allowed = allowed_map.get(package_name)
        if allowed is None:
            missing_contracts.append(package_name)
            continue

        extra = sorted(dep for dep in internal if dep not in allowed)
        if extra:
            dependency_violations.append(
                f'{package_name}: unexpected internal deps {extra} (allowed {sorted(allowed)})'
            )

    stale_contracts = sorted(package for package in allowed_map if package not in seen_packages)

    if policy_violations:
        emit_line('ERROR: Assembly dependency policy violations detected:', file=sys.stderr)
        for line in policy_violations:
            emit_line(f'- {line}', file=sys.stderr)
        return 1

    if missing_contracts:
        missing = ', '.join(sorted(missing_contracts))
        emit_line(
            f'ERROR: Missing assembly dependency contract rows: {missing}',
            file=sys.stderr,
        )
        return 1

    if stale_contracts:
        stale = ', '.join(stale_contracts)
        emit_line(
            f'ERROR: Assembly dependency contract has stale rows: {stale}',
            file=sys.stderr,
        )
        return 1

    if dependency_violations:
        emit_line('ERROR: Assembly dependency contract violations detected:', file=sys.stderr)
        for line in dependency_violations:
            emit_line(f'- {line}', file=sys.stderr)
        return 1

    emit_line('Assembly dependency contract check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
