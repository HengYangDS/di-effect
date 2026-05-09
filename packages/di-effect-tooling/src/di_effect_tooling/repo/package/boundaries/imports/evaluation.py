"""Package import-contract evaluation helpers.

Responsibility: compare discovered internal imports against declared dependencies and assembly contracts.
Usage: import from package-owned CLI surfaces and focused repository tests.
Boundary: package metadata comparison only; no CLI reporting or cache persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import AbstractSet
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.repo.policy.contracts.dependencies.assembly as assembly_dependency_policy
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.packaging.project_dependencies import collect_project_requirements
from di_effect_tooling.repo.package.boundaries.imports.discovery import (
    collect_internal_package_imports,
)
from di_effect_tooling.repo.package.boundaries.imports.results import PackageImportContractFinding
from di_effect_tooling.repo.package.boundaries.imports.results import PackageImportContractSummary
from di_effect_tooling.repo.package.inventory.records import PackageRecord

# ============================================================================
# Public API
# ============================================================================


def collect_package_import_contract_finding(
    package: PackageRecord,
    *,
    root: Optional[Path] = None,
    allowed_internal_dependencies: Optional[Mapping[str, AbstractSet[str]]] = None,
) -> Optional[PackageImportContractFinding]:
    """Return package import-contract findings for one package record."""
    src_dir = package.src_path
    if not src_dir.exists():
        return None
    package_name = package.name
    source_label = _path_label(package.pyproject_path, root)
    declared = _internal_deps(package, source_label=source_label)
    imported = collect_internal_package_imports(src_dir)
    imported.discard(package_name)

    allowed_by_package = (
        _allowed_internal_dependencies()
        if allowed_internal_dependencies is None
        else allowed_internal_dependencies
    )
    allowed = allowed_by_package.get(package_name)
    missing = tuple(sorted(dep for dep in imported if dep not in declared))
    unexpected = (
        () if allowed is None else tuple(sorted(dep for dep in imported if dep not in allowed))
    )
    unused = tuple(sorted(dep for dep in declared if dep not in imported))
    return PackageImportContractFinding(
        package_name=package_name,
        missing=missing,
        unexpected=unexpected,
        unused=unused,
        missing_contract=allowed is None,
    )


def collect_package_import_contract_summary(
    packages: Sequence[PackageRecord],
    *,
    root: Optional[Path] = None,
    allowed_internal_dependencies: Optional[Mapping[str, AbstractSet[str]]] = None,
) -> PackageImportContractSummary:
    """Return aggregated import-contract results for one package set."""
    missing_contracts: List[str] = []
    violations: List[PackageImportContractFinding] = []
    unused_dependencies: List[Tuple[str, Tuple[str, ...]]] = []
    for package in packages:
        finding = collect_package_import_contract_finding(
            package,
            root=root,
            allowed_internal_dependencies=allowed_internal_dependencies,
        )
        if finding is None:
            continue
        if finding.missing_contract:
            missing_contracts.append(finding.package_name)
            continue
        if finding.missing or finding.unexpected:
            violations.append(finding)
        if finding.unused:
            unused_dependencies.append((finding.package_name, finding.unused))
    return PackageImportContractSummary(
        missing_contracts=tuple(sorted(missing_contracts)),
        violations=tuple(violations),
        unused_dependencies=tuple(unused_dependencies),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _allowed_internal_dependencies() -> Mapping[str, AbstractSet[str]]:
    return {
        assembly: set(dependencies)
        for assembly, dependencies in (
            assembly_dependency_policy.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES.items()
        )
    }


def _internal_deps(package: PackageRecord, *, source_label: str = 'project') -> Set[str]:
    internal: Set[str] = set()
    for dep in collect_project_requirements(
        package.project,
        source_label=source_label,
        include_optional=True,
    ):
        if _is_self_extra(dep, package.name):
            continue
        name = parse_requirement_name(dep)
        if name and name.startswith('di-effect-'):
            internal.add(name)
    return internal


def _is_self_extra(requirement: str, project_name: str) -> bool:
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _path_label(path: Path, root: Optional[Path] = None) -> str:
    if root is None:
        return path.as_posix()
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
