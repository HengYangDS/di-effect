"""Dependency-alignment helpers for release documentation version bumps.

Responsibility: align internal release-train dependency floors in project dependency metadata.
Usage: import from sibling version-bump planning only.
Boundary: dependency metadata transformation only; pyproject I/O and CLI orchestration live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.packaging.project_dependencies import extract_project_optional_dependencies

from .config import INTERNAL_DEPENDENCY_FLOOR_RE
from .models import _DependencyAlignment

# ============================================================================
# Private Helpers
# ============================================================================


def _align_project_dependencies(
    project: Dict[str, object],
    *,
    package_name: str,
    target_version: str,
    source_label: str,
) -> _DependencyAlignment:
    updated_project = dict(project)
    replacements: List[Tuple[str, str]] = []
    total_updates = 0
    dependencies_changed = False

    dependencies = extract_project_dependencies(project, source_label=source_label)
    updated_dependencies, dependency_updates, dependency_replacements = _align_dependency_list(
        dependencies,
        package_name=package_name,
        target_version=target_version,
        source_label=source_label,
    )
    if dependency_updates:
        updated_project['dependencies'] = updated_dependencies
        replacements.extend(dependency_replacements)
        total_updates += dependency_updates
        dependencies_changed = True

    optional_dependencies = extract_project_optional_dependencies(
        project, source_label=source_label
    )
    if optional_dependencies:
        updated_optional_dependencies = dict(optional_dependencies)
        optional_changed = False
        for group_name, requirements in optional_dependencies.items():
            (
                updated_requirements,
                requirement_updates,
                requirement_replacements,
            ) = _align_dependency_list(
                requirements,
                package_name=package_name,
                target_version=target_version,
                source_label=f'{source_label} [{group_name}]',
            )
            if requirement_updates:
                updated_optional_dependencies[group_name] = updated_requirements
                replacements.extend(requirement_replacements)
                total_updates += requirement_updates
                optional_changed = True
        if optional_changed:
            updated_project['optional-dependencies'] = updated_optional_dependencies

    return _DependencyAlignment(
        project=updated_project,
        replacements=tuple(_dedupe_replacements(replacements)),
        total_updates=total_updates,
        dependencies_changed=dependencies_changed,
    )


def _dedupe_replacements(replacements: Sequence[Tuple[str, str]]) -> List[Tuple[str, str]]:
    unique: List[Tuple[str, str]] = []
    seen = set()
    for replacement in replacements:
        if replacement in seen:
            continue
        seen.add(replacement)
        unique.append(replacement)
    return unique


def _align_dependency_list(
    requirements: Sequence[str],
    *,
    package_name: str,
    target_version: str,
    source_label: str,
) -> Tuple[List[str], int, List[Tuple[str, str]]]:
    updated_requirements: List[str] = []
    replacements: List[Tuple[str, str]] = []
    update_count = 0
    for requirement in requirements:
        updated_requirement = _align_internal_dependency_requirement(
            requirement,
            package_name=package_name,
            target_version=target_version,
            source_label=source_label,
        )
        updated_requirements.append(updated_requirement)
        if updated_requirement == requirement:
            continue
        replacements.append((requirement, updated_requirement))
        update_count += 1
    return updated_requirements, update_count, replacements


def _align_internal_dependency_requirement(
    requirement: str,
    *,
    package_name: str,
    target_version: str,
    source_label: str,
) -> str:
    dependency_name = parse_requirement_name(requirement)
    if dependency_name is None or not dependency_name.startswith('di-effect-'):
        return requirement
    if dependency_name == package_name.lower():
        return requirement

    requirement_body, separator, marker = requirement.partition(';')
    match = INTERNAL_DEPENDENCY_FLOOR_RE.fullmatch(requirement_body)
    if match is None:
        message = (
            f'{source_label}: internal dependency {requirement!r} must declare a direct >=X.Y.Z floor for release '
            'bump alignment'
        )
        raise CLIError(message, exit_code=2)

    if match.group('version') == target_version:
        return requirement

    updated_body = f'{match.group("prefix")}{target_version}'
    if not separator:
        return updated_body
    return f'{updated_body}{separator}{marker}'
