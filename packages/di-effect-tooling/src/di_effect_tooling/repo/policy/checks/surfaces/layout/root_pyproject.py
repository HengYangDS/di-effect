"""Root pyproject contract issue collection helpers.

Responsibility: enforce the repo-root host-env contract encoded in ``pyproject.toml``.
Usage: import from package-owned CLI surfaces or focused regression tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.repo.config.pyproject import find_repo_pyproject_mapping
from di_effect_tooling.repo.config.pyproject import find_repo_pyproject_value
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Root pyproject contract'
CHECK_HINT = (
    'root pyproject.toml must keep `[tool.uv] package = false` and `managed = false` while '
    'mirroring the canonical package project.version so repo root remains a tooling/config '
    'surface rather than a uv-managed project environment'
)
_TOOL_UV_PATH = ('tool', 'uv')
_REQUIRED_FALSE_FLAGS = ('package', 'managed')

# ============================================================================
# Public API
# ============================================================================


def collect_root_pyproject_contract_issues(root: Path) -> List[str]:
    """Collect repo-root ``pyproject.toml`` contract issues."""
    issues = []
    tool_uv = find_repo_pyproject_mapping(root, path=_TOOL_UV_PATH)
    if tool_uv is None:
        issues.append('missing [tool.uv] table')
    else:
        for key in _REQUIRED_FALSE_FLAGS:
            value = tool_uv.get(key)
            if value is not False:
                issues.append(f'tool.uv.{key}: expected false, got {value!r}')

    project_version = find_repo_pyproject_value(root, path=('project', 'version'))
    if not isinstance(project_version, str) or not project_version.strip():
        issues.append(f'project.version: expected non-empty string, got {project_version!r}')
        return issues

    canonical_version = _canonical_package_version(root)
    if project_version.strip() != canonical_version:
        issues.append(
            f'project.version: expected canonical package version {canonical_version!r}, got {project_version!r}'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _canonical_package_version(root: Path) -> str:
    canonical_name = load_package_topology_policy(root).canonical_package
    for package in collect_package_records_or_raise(root=root):
        if package.name != canonical_name:
            continue
        version = package.project.get('version')
        if not isinstance(version, str) or not version.strip():
            message = f'{package.pyproject_path.relative_to(root).as_posix()}: missing non-empty [project].version'
            raise ValueError(message)
        return version.strip()
    message = f'canonical package {canonical_name!r} not found among tracked package metadata'
    raise ValueError(message)
