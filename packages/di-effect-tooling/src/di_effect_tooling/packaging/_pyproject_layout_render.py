"""Pyproject layout section renderers.

Responsibility: Render normalized pyproject sections from validated metadata inputs.
Usage: Imported by packaging pyproject layout modules only.
Boundary: Pure rendering helpers; no filesystem reads or writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Sequence

from ._pyproject_layout_support import _format_authors
from ._pyproject_layout_support import _format_dependencies
from ._pyproject_layout_support import _format_optional
from ._pyproject_layout_support import _format_scripts
from ._pyproject_layout_support import _load_build_target_tables
from ._pyproject_layout_support import _major
from ._pyproject_layout_support import _render_force_include_section
from ._pyproject_layout_support import _render_license_line
from ._pyproject_layout_support import _render_readme_line
from ._pyproject_layout_support import _require_mapping_key
from ._pyproject_layout_support import _require_string_list
from ._pyproject_layout_support import _require_string_mapping
from ._pyproject_layout_support import _toml_str

# ============================================================================
# Private Helpers
# ============================================================================


def _render_build_system(data: Mapping[str, object], path: Path) -> List[str]:
    """Render the build-system section.

    Args:
        data (Mapping[str, object]): Value for `data`.
        path (Path): Value for `path`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    lines: List[str] = []
    lines.extend(_major('Build System Configuration'))
    lines.append('[build-system]')
    if 'build-system' not in data:
        raise TypeError(f'Missing [build-system] table in {path}')
    build_system = data['build-system']
    if not isinstance(build_system, Mapping):
        raise TypeError(f'Invalid [build-system] table in {path}')
    if 'requires' not in build_system or 'build-backend' not in build_system:
        raise TypeError(f'Missing build-system.requires/build-backend in {path}')
    requires = build_system['requires']
    backend = build_system['build-backend']
    if not isinstance(requires, list) or not all(isinstance(item, str) for item in requires):
        raise TypeError(f'Invalid build-system.requires in {path}')
    if not isinstance(backend, str) or not backend.strip():
        raise TypeError(f'Invalid build-system.build-backend in {path}')
    lines.append(f'requires = {json.dumps(requires, ensure_ascii=True)}')
    lines.append(f'build-backend = {_toml_str(backend.strip())}')
    lines.append('')
    return lines


def _render_project_metadata(
    project: Mapping[str, object],
    path: Path,
    *,
    name: str,
    version: str,
    description: str,
    requires_python: str,
) -> List[str]:
    """Render the project metadata section.

    Args:
        project (Mapping[str, object]): Value for `project`.
        path (Path): Value for `path`.
        name (str): Value for `name`.
        version (str): Value for `version`.
        description (str): Value for `description`.
        requires_python (str): Value for `requires_python`.

    Returns:
        List[str]: Computed result.
    """
    lines: List[str] = []
    lines.extend(_major('Project Metadata'))
    lines.append('[project]')
    lines.append(f'name = {_toml_str(name)}')
    lines.append(f'version = {_toml_str(version)}')
    lines.append(f'description = {_toml_str(description)}')
    lines.append(_render_readme_line(_require_mapping_key(project, 'readme', path), path))
    lines.append(f'requires-python = {_toml_str(requires_python)}')
    lines.append(_render_license_line(_require_mapping_key(project, 'license', path), path))
    lines.extend(_format_authors(_require_mapping_key(project, 'authors', path)))
    lines.append('')
    return lines


def _render_dependencies_section(
    name: str,
    project: Mapping[str, object],
    internal_order: Sequence[str],
    path: Path,
) -> List[str]:
    """Render the dependencies section.

    Args:
        name (str): Value for `name`.
        project (Mapping[str, object]): Value for `project`.
        internal_order (Sequence[str]): Value for `internal_order`.
        path (Path): Value for `path`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    deps = _require_mapping_key(project, 'dependencies', path)
    if not isinstance(deps, list):
        raise TypeError(f'Invalid project.dependencies in {path}')
    lines: List[str] = []
    lines.extend(_major('Runtime Dependencies'))
    lines.extend(_format_dependencies(name, deps, internal_order))
    lines.append('')
    return lines


def _render_scripts_section(project: Mapping[str, object], path: Path) -> List[str]:
    """Render the scripts section.

    Args:
        project (Mapping[str, object]): Value for `project`.
        path (Path): Value for `path`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if 'scripts' not in project:
        return []
    scripts = project['scripts']
    if not scripts:
        return []
    if not isinstance(scripts, dict):
        raise TypeError(f'Invalid project.scripts in {path}')
    lines = []
    lines.extend(_format_scripts(scripts))
    lines.append('')
    return lines


def _render_optional_section(name: str, project: Mapping[str, object], path: Path) -> List[str]:
    """Render the optional dependencies section.

    Args:
        name (str): Value for `name`.
        project (Mapping[str, object]): Value for `project`.
        path (Path): Value for `path`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if 'optional-dependencies' not in project:
        return []
    optional = project['optional-dependencies']
    if not optional:
        return []
    if not isinstance(optional, dict):
        raise TypeError(f'Invalid project.optional-dependencies in {path}')
    lines = []
    lines.extend(_format_optional(name, optional))
    lines.append('')
    return lines


def _render_build_tool_section(data: Mapping[str, object], path: Path) -> List[str]:
    """Render the build tool section.

    Args:
        data (Mapping[str, object]): Value for `data`.
        path (Path): Value for `path`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    lines: List[str] = []
    lines.extend(_major('Build Tool Configuration'))
    lines.append('[tool.hatch.build.targets.wheel]')
    wheel, sdist = _load_build_target_tables(data, path)
    if 'include' not in wheel or 'sources' not in wheel:
        raise TypeError(f'Missing wheel.include/wheel.sources in {path}')
    include = _require_string_list(wheel['include'], label='wheel.include', path=path)
    sources = _require_string_list(wheel['sources'], label='wheel.sources', path=path)
    wheel_force_include = _require_string_mapping(
        wheel.get('force-include'),
        label='wheel.force-include',
        path=path,
    )
    sdist_force_include = _require_string_mapping(
        sdist.get('force-include'),
        label='sdist.force-include',
        path=path,
    )
    lines.append(f'include = {json.dumps(include, ensure_ascii=True)}')
    lines.append(f'sources = {json.dumps(sources, ensure_ascii=True)}')
    lines.append('')
    _render_force_include_section(
        lines,
        heading='[tool.hatch.build.targets.wheel.force-include]',
        values=wheel_force_include,
    )
    _render_force_include_section(
        lines,
        heading='[tool.hatch.build.targets.sdist.force-include]',
        values=sdist_force_include,
    )
    return lines
