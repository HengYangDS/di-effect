"""Canonical project metadata mismatch helpers.

Responsibility: compare one package project state against canonical normalized metadata.
Usage: import from metadata consistency orchestration or focused tests.
Boundary: mismatch reporting only; canonical loading lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_tooling.repo.package.metadata.consistency.canonical.normalization import (
    normalize_authors,
)
from di_effect_tooling.repo.package.metadata.consistency.canonical.normalization import (
    normalize_build_system,
)
from di_effect_tooling.repo.package.metadata.consistency.canonical.normalization import (
    normalize_license,
)
from di_effect_tooling.repo.package.metadata.consistency.canonical.normalization import (
    normalize_readme,
)
from di_effect_tooling.repo.package.metadata.consistency.canonical.record import (
    CanonicalPackageMetadata,
)

# ============================================================================
# Public API
# ============================================================================


def project_metadata_mismatches(
    name: str,
    project: Dict[str, object],
    data: Dict[str, object],
    canonical: CanonicalPackageMetadata,
) -> List[str]:
    """Return per-package metadata mismatches against the canonical package."""
    mismatches: List[str] = []
    version = project.get('version')
    requires = project.get('requires-python')
    license_value = normalize_license(project.get('license'))
    readme_value = normalize_readme(project.get('readme'))
    authors_value = normalize_authors(project.get('authors'))
    build_value = normalize_build_system(data.get('build-system'))

    if version != canonical.version:
        mismatches.append(f'{name}: version {version!r} != {canonical.version!r}')
    if requires != canonical.requires:
        mismatches.append(f'{name}: requires-python {requires!r} != {canonical.requires!r}')
    if license_value != canonical.license_value:
        mismatches.append(f'{name}: license {license_value!r} != {canonical.license_value!r}')
    if readme_value != canonical.readme_value:
        mismatches.append(
            f'{name}: readme {project.get("readme")!r} != {canonical.project.get("readme")!r}'
        )
    if authors_value != canonical.authors_value:
        mismatches.append(
            f'{name}: authors {project.get("authors")!r} != {canonical.project.get("authors")!r}'
        )
    if build_value != canonical.build_value:
        mismatches.append(f'{name}: build-system {build_value!r} != {canonical.build_value!r}')
    return mismatches
