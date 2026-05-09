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
# Public API
# ============================================================================


def collect_internal_package_names(packages: Sequence[PackageRecord]) -> Set[str]:
    """Return normalized internal package names from package records."""
    return {package.name.lower() for package in packages if package.name.strip()}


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
