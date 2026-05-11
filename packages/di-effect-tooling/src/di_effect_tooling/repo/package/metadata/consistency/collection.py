"""Package metadata consistency issue collection.

Responsibility: collect tracked package metadata mismatches against the canonical package contract and topology policy.
Usage: import from package-owned CLI surfaces and focused repository policy tests.
Boundary: issue collection only; canonical normalization and topology rules live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.policy.topology.loading import PackageTopologyPolicy

from . import topology as topology_module
from .canonical import mismatches as canonical_mismatch_module
from .canonical.normalization import normalize_authors
from .canonical.normalization import normalize_build_system
from .canonical.normalization import normalize_license
from .canonical.normalization import normalize_readme
from .canonical.record import CanonicalPackageMetadata

# ============================================================================
# Public API
# ============================================================================


def collect_package_metadata_consistency_issues(
    package_records: Sequence[PackageRecord],
    topology_policy: PackageTopologyPolicy,
) -> List[str]:
    """Return metadata consistency issues for one package selection."""
    packages: Dict[str, Path] = {
        package.name: package.pyproject_path for package in package_records
    }
    mismatches = topology_module.topology_metadata_mismatches(packages, topology_policy)
    try:
        canonical = _load_canonical_package_metadata(
            packages,
            package_records,
            canonical_package=topology_policy.canonical_package,
        )
    except (TypeError, ValueError) as exc:
        mismatches.append(str(exc))
        return mismatches

    for package in sorted(package_records, key=lambda item: item.name):
        mismatches.extend(
            canonical_mismatch_module.project_metadata_mismatches(
                package.name,
                package.project,
                package.data,
                canonical,
            )
        )
    return mismatches


# ============================================================================
# Private Helpers
# ============================================================================


def _load_canonical_package_metadata(
    packages: Dict[str, Path],
    package_records: Sequence[PackageRecord],
    *,
    canonical_package: str,
) -> CanonicalPackageMetadata:
    canonical_path = packages.get(canonical_package)
    if canonical_path is None:
        raise ValueError(f'Canonical package {canonical_package!r} not found.')
    canonical_record = next(
        (package for package in package_records if package.pyproject_path == canonical_path),
        None,
    )
    if canonical_record is None:
        raise ValueError(f'Canonical package {canonical_package!r} not found.')
    if not isinstance(canonical_record.project, dict):
        raise TypeError('Canonical pyproject missing [project] table.')
    return CanonicalPackageMetadata(
        project=canonical_record.project,
        version=canonical_record.project.get('version'),
        requires=canonical_record.project.get('requires-python'),
        license_value=normalize_license(canonical_record.project.get('license')),
        readme_value=normalize_readme(canonical_record.project.get('readme')),
        authors_value=normalize_authors(canonical_record.project.get('authors')),
        build_value=normalize_build_system(canonical_record.data.get('build-system')),
    )
