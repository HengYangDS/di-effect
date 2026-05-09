"""Update planning for release documentation version bumps.

Responsibility: resolve tracked package order and compute pending version, dependency, and
requirements edits.
Usage: import from the bump CLI only.
Boundary: planning only; user-facing rendering and CLI orchestration live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.package.cli.metadata.requirements as package_requirements_generator
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy
from di_effect_tooling.runtime.shape import mapping_or_empty

from .config import ROOT_PYPROJECT_REL_PATH
from .dependencies import _align_project_dependencies
from .models import _PackageUpdate
from .models import _VersionEdit
from .pyproject import read_project_version
from .pyproject import render_updated_pyproject_content

# ============================================================================
# Public API
# ============================================================================


def package_records(root: Path) -> Tuple[Tuple[PackageRecord, ...], Path]:
    """Return tracked package records in release order plus the canonical package path."""
    package_records_list = collect_package_records_or_raise(root=root)
    packages_by_name = {package.name: package for package in package_records_list}
    canonical_name = load_package_topology_policy().canonical_package
    canonical_package = packages_by_name.get(canonical_name)
    if canonical_package is None:
        message = f'canonical package {canonical_name!r} not found among tracked package records'
        raise CLIError(message, exit_code=2)

    canonical_path = canonical_package.pyproject_path
    ordered_packages = [canonical_package]
    ordered_packages.extend(
        package
        for package in sorted(package_records_list, key=lambda item: item.name)
        if package.pyproject_path != canonical_path
    )
    return tuple(ordered_packages), canonical_path


def collect_updates(
    root: Path,
    *,
    packages: Sequence[PackageRecord],
    target_version: str,
    update_root: bool,
) -> Tuple[Tuple[_PackageUpdate, ...], Optional[_VersionEdit]]:
    """Return tracked package updates and optional repo-root version edit."""
    package_updates: List[_PackageUpdate] = []
    for package in packages:
        update = _package_update_for_package(root, package=package, target_version=target_version)
        if update is not None:
            package_updates.append(update)
    root_edit: Optional[_VersionEdit] = None
    if update_root:
        root_edit = _read_version_edit_for_path(root / ROOT_PYPROJECT_REL_PATH, target_version)
    return tuple(package_updates), root_edit


def read_package_requirements_path(package: PackageRecord) -> Path:
    """Return one package requirements.txt path."""
    return package.directory / 'requirements.txt'


# ============================================================================
# Private Helpers
# ============================================================================


def _read_version_edit_for_path(path: Path, target_version: str) -> Optional[_VersionEdit]:
    current_version = read_project_version(path)
    if current_version == target_version:
        return None
    return _VersionEdit(path=path, old_version=current_version, new_version=target_version)


def _package_update_for_package(
    root: Path,
    *,
    package: PackageRecord,
    target_version: str,
) -> Optional[_PackageUpdate]:
    pyproject_path = package.pyproject_path
    old_version = read_project_version(pyproject_path)
    project_data = mapping_or_empty(package.data)
    project = mapping_or_empty(project_data.get('project'))
    if not project:
        message = f'{format_path(pyproject_path, root)}: missing [project] section'
        raise CLIError(message, exit_code=2)

    alignment = _align_project_dependencies(
        project,
        package_name=package.name,
        target_version=target_version,
        source_label=format_path(pyproject_path, root),
    )
    version_changed = old_version != target_version
    if not version_changed and alignment.total_updates == 0:
        return None

    pyproject_content = render_updated_pyproject_content(
        pyproject_path,
        version=target_version if version_changed else None,
        dependency_replacements=alignment.replacements,
    )

    requirements_content = None
    if alignment.dependencies_changed:
        updated_data = dict(project_data)
        updated_data['project'] = alignment.project
        updated_package = PackageRecord(
            name=package.name,
            directory=package.directory,
            pyproject_path=package.pyproject_path,
            project=alignment.project,
            data=updated_data,
        )
        rendered_requirements = package_requirements_generator._format_requirements(
            root, updated_package
        )
        if (
            read_text_optional(read_package_requirements_path(package), encoding='utf-8')
            != rendered_requirements
        ):
            requirements_content = rendered_requirements

    return _PackageUpdate(
        package=package,
        old_version=old_version,
        new_version=target_version,
        dependency_floor_updates=alignment.total_updates,
        pyproject_content=pyproject_content,
        requirements_content=requirements_content,
    )
