"""Package inventory dependency helpers.

Responsibility: expose validated dependency views derived from tracked package records.
Usage: import from repo-owned policy, metadata, and packaging helpers.
Boundary: dependency extraction only; no pyproject traversal or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Sequence
from typing import Set

from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.packaging.project_dependencies import extract_project_optional_dependencies
from di_effect_tooling.repo.package.inventory.records import PackageRecord

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc
MINIMUM_VERSION_OPERATORS = frozenset({'>=', '>', '==', '~=', '==='})

# ============================================================================
# Public API
# ============================================================================


def collect_internal_package_names(packages: Sequence[PackageRecord]) -> Set[str]:
    """Return normalized internal package names from package records."""
    return {package.name.lower() for package in packages if package.name.strip()}


def has_minimum_version(requirement: Requirement) -> bool:
    """Return whether a parsed requirement carries a dependency floor or direct URL."""
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MINIMUM_VERSION_OPERATORS for spec in requirement.specifier)


def parse_dependency_requirement(value: str) -> Requirement:
    """Parse one external dependency requirement using the repo-wide parser owner."""
    return Requirement(value)


def extract_package_dependencies(package: PackageRecord) -> List[str]:
    """Return validated project.dependencies entries for one package."""
    return extract_project_dependencies(
        package.project,
        source_label=str(package.pyproject_path),
    )


def extract_package_optional_dependencies(package: PackageRecord) -> Dict[str, List[str]]:
    """Return validated project.optional-dependencies entries for one package."""
    return extract_project_optional_dependencies(
        package.project,
        source_label=str(package.pyproject_path),
    )
