"""Package deployment/build/install contract composition.

Responsibility: compose canonical package deployment checks from release docs and version-alignment kernels.
Usage: import from package-owned CLI surfaces or focused package tests.
Boundary: orchestration only; detailed release-surface and version-alignment logic lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.repo.package.layout.root import collect_package_root_layout_issues
from di_effect_tooling.repo.requirements.groups.dev import collect_dev_requirements

from .release_docs.issues import collect_release_surface_contract_issues
from .version_alignment.issues import collect_prepare_release_version_alignment_issues
from .version_alignment.issues import collect_release_version_alignment_issues

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_BUILD_FRONTEND = 'build'

# ============================================================================
# Public API
# ============================================================================


def collect_release_prepare_preflight_issues(
    root: Path, *, version: Optional[str] = None
) -> List[str]:
    """Collect deployment-surface issues that the prepare workflow cannot repair itself."""
    issues = collect_package_root_layout_issues(root)
    issues.extend(_check_build_frontend_requirement(root))
    issues.extend(collect_prepare_release_version_alignment_issues(root, expected_version=version))
    return issues


def collect_package_deployment_contract_issues(root: Path) -> List[str]:
    """Collect package deployment contract issues from code and docs surfaces."""
    issues = collect_package_root_layout_issues(root)
    issues.extend(_check_build_frontend_requirement(root))
    issues.extend(collect_release_surface_contract_issues(root))
    issues.extend(collect_release_version_alignment_issues(root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _check_build_frontend_requirement(root: Path) -> List[str]:
    try:
        requirements = collect_dev_requirements(root)
    except (TypeError, ValueError) as exc:
        return [str(exc)]

    names = {
        parse_requirement_name(requirement)
        for requirement in requirements
        if parse_requirement_name(requirement)
    }
    if REQUIRED_BUILD_FRONTEND in names:
        return []
    return [
        f'pyproject.toml: missing canonical dev requirement for package build front-end `{REQUIRED_BUILD_FRONTEND}`'
    ]
