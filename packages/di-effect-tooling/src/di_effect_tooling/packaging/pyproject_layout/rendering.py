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

from di_effect_tooling.runtime.shape import mapping_or_empty

from . import formatting

# ============================================================================
# Public API
# ============================================================================


def render_build_system(data: Mapping[str, object], path: Path) -> List[str]:
    """Render the build-system section."""
    lines: List[str] = []
    lines.extend(formatting._major('Build System Configuration'))
    lines.append('[build-system]')
    if 'build-system' not in data:
        raise TypeError(f'Missing [build-system] table in {path}')
    build_system = data['build-system']
    if not isinstance(build_system, Mapping):
        raise TypeError(f'Invalid [build-system] table in {path}')
    build_system_map = mapping_or_empty(build_system)
    if 'requires' not in build_system_map or 'build-backend' not in build_system_map:
        raise TypeError(f'Missing build-system.requires/build-backend in {path}')
    requires = formatting._require_string_list(
        build_system_map.get('requires'),
        label='build-system.requires',
        path=path,
    )
    backend = build_system_map.get('build-backend')
    if not isinstance(backend, str) or not backend.strip():
        raise TypeError(f'Invalid build-system.build-backend in {path}')
    lines.append(f'requires = {json.dumps(requires, ensure_ascii=True)}')
    lines.append(f'build-backend = {formatting._toml_str(backend.strip())}')
    lines.append('')
    return lines


def render_project_metadata(
    project: Mapping[str, object],
    path: Path,
    *,
    name: str,
    version: str,
    description: str,
    requires_python: str,
) -> List[str]:
    """Render the project metadata section."""
    lines: List[str] = []
    lines.extend(formatting._major('Project Metadata'))
    lines.append('[project]')
    lines.append(f'name = {formatting._toml_str(name)}')
    lines.append(f'version = {formatting._toml_str(version)}')
    lines.append(f'description = {formatting._toml_str(description)}')
    lines.append(
        formatting._render_readme_line(
            formatting._require_mapping_key(project, 'readme', path),
            path,
        )
    )
    lines.append(f'requires-python = {formatting._toml_str(requires_python)}')
    lines.append(
        formatting._render_license_line(
            formatting._require_mapping_key(project, 'license', path),
            path,
        )
    )
    lines.extend(
        formatting._format_authors(formatting._require_mapping_key(project, 'authors', path))
    )
    lines.append('')
    return lines


def render_dependencies_section(
    name: str,
    project: Mapping[str, object],
    internal_order: Sequence[str],
    path: Path,
) -> List[str]:
    """Render the dependencies section."""
    deps = formatting._require_mapping_key(project, 'dependencies', path)
    dependencies = formatting._require_string_list(
        deps,
        label='project.dependencies',
        path=path,
    )
    lines: List[str] = []
    lines.extend(formatting._major('Runtime Dependencies'))
    lines.extend(formatting._format_dependencies(name, dependencies, internal_order))
    lines.append('')
    return lines


def render_scripts_section(project: Mapping[str, object], path: Path) -> List[str]:
    """Render the scripts section."""
    if 'scripts' not in project:
        return []
    scripts = project['scripts']
    if not scripts:
        return []
    if not isinstance(scripts, Mapping):
        raise TypeError(f'Invalid project.scripts in {path}')
    lines = []
    lines.extend(formatting._format_scripts(mapping_or_empty(scripts)))
    lines.append('')
    return lines


def render_optional_section(name: str, project: Mapping[str, object], path: Path) -> List[str]:
    """Render the optional dependencies section."""
    if 'optional-dependencies' not in project:
        return []
    optional = project['optional-dependencies']
    if not optional:
        return []
    if not isinstance(optional, Mapping):
        raise TypeError(f'Invalid project.optional-dependencies in {path}')
    lines = []
    lines.extend(formatting._format_optional(name, mapping_or_empty(optional)))
    lines.append('')
    return lines


def render_build_tool_section(data: Mapping[str, object], path: Path) -> List[str]:
    """Render the build tool section."""
    lines: List[str] = []
    lines.extend(formatting._major('Build Tool Configuration'))
    lines.append('[tool.hatch.build.targets.wheel]')
    wheel, sdist = formatting._load_build_target_tables(data, path)
    if 'include' not in wheel or 'sources' not in wheel:
        raise TypeError(f'Missing wheel.include/wheel.sources in {path}')
    include = formatting._require_string_list(
        wheel['include'],
        label='wheel.include',
        path=path,
    )
    sources = formatting._require_string_list(
        wheel['sources'],
        label='wheel.sources',
        path=path,
    )
    wheel_force_include = formatting._require_string_mapping(
        wheel.get('force-include'),
        label='wheel.force-include',
        path=path,
    )
    sdist_force_include = formatting._require_string_mapping(
        sdist.get('force-include'),
        label='sdist.force-include',
        path=path,
    )
    lines.append(f'include = {json.dumps(include, ensure_ascii=True)}')
    lines.append(f'sources = {json.dumps(sources, ensure_ascii=True)}')
    lines.append('')
    formatting._render_force_include_section(
        lines,
        heading='[tool.hatch.build.targets.wheel.force-include]',
        values=wheel_force_include,
    )
    formatting._render_force_include_section(
        lines,
        heading='[tool.hatch.build.targets.sdist.force-include]',
        values=sdist_force_include,
    )
    return lines
