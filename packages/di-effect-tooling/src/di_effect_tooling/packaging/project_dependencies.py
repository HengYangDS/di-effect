"""Shared project dependency extraction helpers.

Responsibility: Validate and normalize ``[project]`` dependency declarations.
Usage: Import extract_project_dependencies()/extract_project_optional_dependencies().
Boundary: Pure metadata normalization only; no filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import List
from typing import Mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_project_requirements',
    'extract_project_dependencies',
    'extract_project_optional_dependencies',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_dependency_entries(
    raw_dependencies: object,
    *,
    source_label: str,
    field_label: str,
) -> List[str]:
    """Return validated dependency entries for one dependency field."""
    if raw_dependencies is None:
        return []
    if not isinstance(raw_dependencies, list):
        message = 'Invalid {0} in {1}'.format(field_label, source_label)
        raise TypeError(message)

    requirements: List[str] = []
    for dependency in raw_dependencies:
        if not isinstance(dependency, str):
            message = 'Invalid dependency entry in {0}: {1!r}'.format(source_label, dependency)
            raise TypeError(message)
        requirements.append(dependency)
    return requirements


# ============================================================================
# Public API
# ============================================================================


def extract_project_dependencies(
    project: Mapping[str, object],
    *,
    source_label: str,
) -> List[str]:
    """Return validated ``project.dependencies`` requirements in source order."""
    return _normalize_dependency_entries(
        project.get('dependencies'),
        source_label=source_label,
        field_label='dependencies',
    )


def extract_project_optional_dependencies(
    project: Mapping[str, object],
    *,
    source_label: str,
) -> Dict[str, List[str]]:
    """Return validated ``project.optional-dependencies`` groups."""
    optional_dependencies = project.get('optional-dependencies')
    if optional_dependencies is None:
        return {}
    if not isinstance(optional_dependencies, MappingABC):
        message = 'Invalid optional-dependencies in {0}'.format(source_label)
        raise TypeError(message)

    groups: Dict[str, List[str]] = {}
    for group_name, dependencies in optional_dependencies.items():
        if not isinstance(group_name, str):
            message = 'Invalid optional dependency group in {0}: {1!r}'.format(
                source_label,
                group_name,
            )
            raise TypeError(message)
        groups[group_name] = _normalize_dependency_entries(
            dependencies,
            source_label=source_label,
            field_label='optional dependency list',
        )
    return groups


def collect_project_requirements(
    project: Mapping[str, object],
    *,
    source_label: str,
    include_optional: bool = False,
) -> List[str]:
    """Return validated dependency requirements, optionally including optional groups."""
    requirements = list(extract_project_dependencies(project, source_label=source_label))
    if not include_optional:
        return requirements

    optional_dependencies = extract_project_optional_dependencies(
        project,
        source_label=source_label,
    )
    for group_requirements in optional_dependencies.values():
        requirements.extend(group_requirements)
    return requirements
