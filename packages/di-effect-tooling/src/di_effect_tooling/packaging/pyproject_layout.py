"""Pyproject layout normalization helpers.

Responsibility: Normalize pyproject.toml ordering for tooling and policy checks.
Usage: Call render_pyproject/load_ecosystem_order in packaging scripts.
Boundary: Reads pyproject and docs; no build execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.repo.packages import iter_package_pyprojects as _iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'iter_package_pyprojects',
    'load_ecosystem_order',
    'render_pyproject',
]

# ============================================================================
# Types and Constants
# ============================================================================

MAJOR_DIVIDER = '# =============================================================================='
MINOR_DIVIDER = '# ---------------------------------------------------------------------------'
MIN_VARIANTS = 2

PROJECT_KEY_ORDER = (
    'name',
    'version',
    'description',
    'readme',
    'requires-python',
    'license',
    'authors',
    'dependencies',
)

DEFAULT_INTERNAL_ORDER = [
    'di-effect-core',
    'di-effect-compat',
    'di-effect-stdlib',
    'di-effect-fp',
    'di-effect-data',
    'di-effect-validators',
    'di-effect-perf',
    'di-effect-async',
    'di-effect-test',
    'di-effect-cli',
    'di-effect-tooling',
    'di-effect-text',
    'di-effect-security',
    'di-effect-serialization',
    'di-effect-system',
    'di-effect-collections',
    'di-effect-web',
    'di-effect-db',
    'di-effect-cloud',
    'di-effect-stream',
    'di-effect-distributed',
    'di-effect-dataframe',
    'di-effect-reactive',
    'di-effect-observability',
    'di-effect-events',
    'di-effect-saga',
    'di-effect-orchestration',
    'di-effect-dataeng',
    'di-effect-governance',
    'di-effect-ai',
    'di-effect-api',
]

RUNTIME_GROUPS = [
    ('Foundation (Type System + Metadata)', ['attrs', 'typing-extensions', 'packaging']),
    ('Immutable Data', ['pyrsistent']),
    ('Plugin/Runtime', ['pluggy', 'lazy-object-proxy']),
    ('Caching/Resilience', ['cachetools', 'tenacity']),
    ('CLI Runtime', ['click', 'typer']),
    ('Test Runtime', ['pytest']),
]

COMPAT_GROUPS = [
    ('Foundation (Type System + Metadata)', ['attrs', 'typing-extensions', 'packaging']),
    ('Immutable Data', ['pyrsistent']),
    ('Async/Context Backports', ['async-generator', 'contextvars']),
    (
        'Decorators/Dispatch Backports',
        ['backports.cached_property', 'singledispatchmethod'],
    ),
    ('Importlib Metadata/Resources', ['importlib-metadata', 'importlib-resources']),
    ('Graph/Timezone Backports', ['graphlib_backport', 'backports.zoneinfo']),
    ('TOML Parsing', ['tomli']),
]

# ============================================================================
# Public API
# ============================================================================


def iter_package_pyprojects(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package pyproject.toml paths.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Iterable[Path]: pyproject.toml paths.
    """
    return _iter_package_pyprojects(root)


def load_ecosystem_order(root: Optional[Path] = None) -> List[str]:
    """Load package order from the ecosystem plan document.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        List[str]: Ordered package names.
    """
    base = root or repo_root()
    plan_path = base / 'docs' / 'ssot' / 'planning' / '00' / '01_ECOSYSTEM_PLAN.md'
    order: List[str] = []
    if plan_path.exists():
        lines = read_text(plan_path, encoding='utf-8').splitlines()
        for name in _iter_package_table_rows(lines):
            if name.startswith('di-effect-') and name not in order:
                order.append(name)
    return _merge_plan_order(order)


def render_pyproject(path: Path, internal_order: Sequence[str]) -> str:
    """Render a normalized pyproject.toml payload.

    Args:
        path (Path): Pyproject path.
        internal_order (Sequence[str]): Package ordering for internal deps.

    Returns:
        str: Rendered pyproject.toml content.
    """
    data = _load_toml(path)
    project = _project_table(data, path)
    name, version, description, requires_python = _project_core_fields(project, path)

    lines: List[str] = []
    lines.extend(_render_build_system(data, path))
    lines.extend(
        _render_project_metadata(
            project,
            path,
            name=name,
            version=version,
            description=description,
            requires_python=requires_python,
        )
    )
    lines.extend(_render_dependencies_section(name, project, internal_order, path))
    lines.extend(_render_scripts_section(project, path))
    lines.extend(_render_optional_section(name, project, path))
    lines.extend(_render_build_tool_section(data, path))

    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _load_toml(path: Path) -> Dict[str, object]:
    """Load TOML data from a file.

    Args:
        path (Path): TOML file path.

    Returns:
        Dict[str, object]: Parsed TOML data.

    Raises:
        ValueError: If the TOML cannot be parsed.
    """
    try:
        return load_toml_file(str(path))
    except ConfigError as exc:
        message = f'Failed to parse {path}: {exc.message}'
        raise ValueError(message) from exc


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if not stripped.startswith('|'):
        return False
    columns = [col.strip() for col in stripped.strip('|').split('|')]
    if not columns:
        return False
    for col in columns:
        if not col:
            return False
        if any(ch not in '-:' for ch in col):
            return False
    return True


def _iter_package_table_rows(lines: Sequence[str]) -> Iterable[str]:
    idx = 0
    total = len(lines)
    while idx < total:
        line = lines[idx].strip()
        if not line.startswith('|'):
            idx += 1
            continue
        header_cols = [col.strip().lower() for col in line.strip('|').split('|')]
        if (
            'package' not in header_cols
            or idx + 1 >= total
            or not _is_table_separator(lines[idx + 1])
        ):
            idx += 1
            continue
        package_idx = header_cols.index('package')
        idx += 2
        while idx < total:
            row = lines[idx].strip()
            if not row.startswith('|'):
                break
            if _is_table_separator(row):
                idx += 1
                continue
            columns = [col.strip() for col in row.strip('|').split('|')]
            if len(columns) > package_idx:
                yield columns[package_idx].strip().lower()
            idx += 1
        continue


def _merge_plan_order(plan_order: Sequence[str]) -> List[str]:  # noqa: C901
    if not plan_order:
        return list(DEFAULT_INTERNAL_ORDER)
    order = list(plan_order)
    default_index = {name: idx for idx, name in enumerate(DEFAULT_INTERNAL_ORDER)}
    for name in DEFAULT_INTERNAL_ORDER:
        if name in order:
            continue
        insert_at = None
        for idx, existing in enumerate(order):
            existing_index = default_index.get(existing)
            if existing_index is None:
                continue
            if existing_index > default_index[name]:
                insert_at = idx
                break
        if insert_at is None:
            last_known = None
            for idx, existing in enumerate(order):
                if existing in default_index:
                    last_known = idx
            if last_known is None:
                order.append(name)
            else:
                order.insert(last_known + 1, name)
        else:
            order.insert(insert_at, name)
    return order


def _project_table(data: Mapping[str, object], path: Path) -> Dict[str, object]:
    """Return the project table from a pyproject payload.

    Args:
        data (Mapping[str, object]): Parsed pyproject data.
        path (Path): Pyproject file path (for error context).

    Returns:
        Dict[str, object]: Project table mapping.

    Raises:
        TypeError: If the project table is missing or invalid.
    """
    if 'project' not in data:
        raise TypeError(f'Missing [project] table in {path}')
    project = data['project']
    if not isinstance(project, dict):
        raise TypeError(f'Missing [project] table in {path}')
    return project


def _require_mapping_key(project: Mapping[str, object], key: str, path: Path) -> object:
    """Require presence of a key in a mapping.

    Args:
        project (Mapping[str, object]): Source mapping.
        key (str): Required key.
        path (Path): Pyproject path for error context.

    Returns:
        object: Raw mapping value.

    Raises:
        ValueError: If the key is absent.
    """
    if key not in project:
        raise ValueError(f'Missing project.{key} in {path}')
    return project[key]


def _require_str(project: Mapping[str, object], key: str, path: Path) -> str:
    """Require a non-empty string in the project table.

    Args:
        project (Mapping[str, object]): Project table mapping.
        key (str): Project key to validate.
        path (Path): Pyproject file path (for error context).

    Returns:
        str: Validated string value.

    Raises:
        ValueError: If the value is missing or not a string.
    """
    value = _require_mapping_key(project, key, path)
    if not isinstance(value, str) or not value:
        raise ValueError(f'Missing or invalid project.{key} in {path}')
    return value


def _toml_str(value: str) -> str:
    """Return a TOML-safe string literal.

    Args:
        value (str): Raw string value.

    Returns:
        str: JSON-encoded TOML string literal.
    """
    return json.dumps(value, ensure_ascii=True)


def _major(title: str) -> List[str]:
    """Return a major section divider block.

    Args:
        title (str): Section title.

    Returns:
        List[str]: Divider lines.
    """
    return [MAJOR_DIVIDER, f'# {title}', MAJOR_DIVIDER]


def _minor(title: str, indent: int = 0) -> List[str]:
    """Return a minor section divider block.

    Args:
        title (str): Section title.
        indent (int): Indentation level (spaces).

    Returns:
        List[str]: Divider lines.
    """
    prefix = ' ' * indent
    return [f'{prefix}{MINOR_DIVIDER}', f'{prefix}# {title}', f'{prefix}{MINOR_DIVIDER}']


def _format_authors(authors: object) -> List[str]:  # noqa: C901
    """Format author entries for TOML output.

    Args:
        authors (object): Raw authors value from pyproject.

    Returns:
        List[str]: TOML lines for authors.

    Raises:
        TypeError: If authors is not a list.
    """
    if not isinstance(authors, list):
        raise TypeError('project.authors must be a list of tables')
    fragments = []
    for author in authors:
        if isinstance(author, dict):
            if 'name' not in author:
                raise TypeError('project.authors entries must include non-empty name')
            raw_name = author['name']
            if not isinstance(raw_name, str) or not raw_name.strip():
                raise TypeError('project.authors entries must include non-empty name')
            name = _toml_str(raw_name.strip())
            if 'email' in author:
                email = author['email']
                if not isinstance(email, str) or not email.strip():
                    raise TypeError(
                        'project.authors email must be a non-empty string when provided'
                    )
                email_val = _toml_str(email.strip())
                fragments.append(f'{{ name = {name}, email = {email_val} }}')
            else:
                fragments.append(f'{{ name = {name} }}')
        else:
            fragments.append(f'{{ name = {_toml_str(str(author))} }}')

    if not fragments:
        return ['authors = []']
    if len(fragments) == 1:
        return [f'authors = [{fragments[0]}]']

    lines = ['authors = [']
    for idx, fragment in enumerate(fragments):
        sep = ',' if idx < len(fragments) - 1 else ''
        lines.append(f'  {fragment}{sep}')
    lines.append(']')
    return lines


def _collect_group(deps: Sequence[str], names: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Collect dependency entries for a named group.

    Args:
        deps (Sequence[str]): Dependency strings.
        names (Sequence[str]): Dependency names to collect.

    Returns:
        Tuple[List[str], List[str]]: Collected entries and remaining entries.
    """
    buckets = {name: [] for name in names}
    remaining = []
    for dep in deps:
        name = parse_requirement_name(dep) or ''
        if name in buckets:
            buckets[name].append(dep)
        else:
            remaining.append(dep)
    ordered: List[str] = []
    for name in names:
        ordered.extend(_order_variants(buckets[name]))
    return ordered, remaining


def _group_other(deps: Sequence[str]) -> List[str]:
    """Group remaining dependencies by name.

    Args:
        deps (Sequence[str]): Dependency strings.

    Returns:
        List[str]: Ordered dependency strings.
    """
    buckets: Dict[str, List[str]] = {}
    for dep in deps:
        name = parse_requirement_name(dep) or ''
        buckets.setdefault(name, []).append(dep)
    ordered: List[str] = []
    for name in sorted(buckets):
        ordered.extend(_order_variants(buckets[name]))
    return ordered


def _variant_bias(dep: str) -> str:
    """Return a sort bias for dependency variants.

    Args:
        dep (str): Dependency string.

    Returns:
        str: Bias key.
    """
    if ';' not in dep:
        return 'none'
    marker = dep.split(';', 1)[1].strip()
    if 'python_version' not in marker and 'python_full_version' not in marker:
        return 'other'
    if re.search(r'python_(full_)?version\s*<', marker):
        return 'baseline'
    if re.search(r'python_(full_)?version\s*[>]=?', marker):
        return 'modern'
    return 'other'


def _order_variants(deps: Sequence[str]) -> List[str]:
    """Order dependency variants with baseline-first bias when applicable.

    Args:
        deps (Sequence[str]): Dependency strings.

    Returns:
        List[str]: Ordered dependency strings.
    """
    if len(deps) < MIN_VARIANTS:
        return list(deps)
    biases = [_variant_bias(dep) for dep in deps]
    if (
        'modern' in biases
        and 'baseline' in biases
        and all(bias in ('modern', 'baseline') for bias in biases)
    ):
        baseline = [dep for dep, bias in zip(deps, biases) if bias == 'baseline']
        modern = [dep for dep, bias in zip(deps, biases) if bias == 'modern']
        return baseline + modern
    return list(deps)


def _order_optional_items(items: Sequence[str]) -> List[str]:
    """Order optional items by first-seen name and baseline-first variants.

    Args:
        items (Sequence[str]): Optional dependency strings.

    Returns:
        List[str]: Ordered optional dependency strings.
    """
    buckets: Dict[str, List[str]] = {}
    order: List[str] = []
    for item in items:
        name = parse_requirement_name(item) or item
        if name not in buckets:
            buckets[name] = []
            order.append(name)
        buckets[name].append(item)
    ordered: List[str] = []
    for name in order:
        ordered.extend(_order_variants(buckets[name]))
    return ordered


def _normalize_internal(deps: Sequence[str], order: Sequence[str]) -> List[str]:
    """Normalize internal dependency ordering.

    Args:
        deps (Sequence[str]): Dependency strings.
        order (Sequence[str]): Ordered internal package names.

    Returns:
        List[str]: Ordered internal dependency strings.
    """
    index = {name: idx for idx, name in enumerate(order)}

    def sort_key(dep: str) -> Tuple[int, str, str]:
        name = parse_requirement_name(dep) or dep
        return (index.get(name, len(index)), name, dep)

    return sorted(deps, key=sort_key)


def _format_dependencies(
    package: str,
    deps: Sequence[str],
    internal_order: Sequence[str],
) -> List[str]:
    """Format dependency entries into grouped TOML output.

    Args:
        package (str): Package name for group selection.
        deps (Sequence[str]): Dependency strings.
        internal_order (Sequence[str]): Ordered internal package names.

    Returns:
        List[str]: TOML lines for dependencies.
    """
    internal: List[str] = []
    third_party: List[str] = []
    for dep in deps:
        name = parse_requirement_name(dep) or ''
        if name.startswith('di-effect-'):
            internal.append(dep)
        else:
            third_party.append(dep)

    groups: List[Tuple[str, List[str]]] = []
    if internal:
        groups.append(('Internal Dependencies', _normalize_internal(internal, internal_order)))

    group_defs = COMPAT_GROUPS if package == 'di-effect-compat' else RUNTIME_GROUPS
    remaining = list(third_party)
    for title, names in group_defs:
        collected, remaining = _collect_group(remaining, names)
        if collected:
            groups.append((title, collected))

    if remaining:
        groups.append(('Other', _group_other(remaining)))

    lines = ['dependencies = [']
    for idx, (title, items) in enumerate(groups):
        lines.extend(_minor(title, indent=2))
        for item in items:
            lines.append(f'  {_toml_str(item)},')
        if idx != len(groups) - 1:
            lines.append('')
    lines.append(']')
    return lines


def _format_scripts(scripts: Mapping[str, object]) -> List[str]:
    """Format script entries for TOML output.

    Args:
        scripts (Mapping[str, object]): Script mapping.

    Returns:
        List[str]: TOML lines for scripts.
    """
    lines = []
    lines.extend(_major('Entry Points - CLI Scripts'))
    lines.append('[project.scripts]')
    for key in sorted(scripts.keys()):
        value = scripts[key]
        lines.append(f'{key} = {_toml_str(str(value))}')
    return lines


def _format_optional(package: str, optional_deps: Mapping[str, object]) -> List[str]:
    """Format optional dependency sections.

    Args:
        package (str): Package name.
        optional_deps (Mapping[str, object]): Optional dependency mapping.

    Returns:
        List[str]: TOML lines for optional dependency sections.

    Raises:
        TypeError: If an optional group is not a list.
    """
    if not optional_deps:
        return []

    extras = [extra for extra in optional_deps if extra != 'all']

    lines = []
    lines.extend(_major('Optional Dependencies - Capability Groups'))
    lines.append('[project.optional-dependencies]')
    lines.append('')

    if extras:
        lines.extend(_minor('Capability Extras'))
        for extra in extras:
            items = optional_deps[extra]
            if not isinstance(items, list):
                raise TypeError(f'Optional group {extra!r} must be a list')
            lines.append(f'{extra} = [')
            for item in _order_optional_items(items):
                lines.append(f'  {_toml_str(str(item))},')
            lines.append(']')
            lines.append('')

    if extras:
        lines.extend(_minor('Combined Installation Profiles'))
        lines.append('all = [')
        for extra in extras:
            value = f'{package}[{extra}]'
            lines.append(f'  {_toml_str(value)},')
        lines.append(']')

    return lines


def _project_core_fields(project: Mapping[str, object], path: Path) -> Tuple[str, str, str, str]:
    """Return core project fields from a pyproject mapping.

    Args:
        project (Mapping[str, object]): Project table mapping.
        path (Path): Pyproject file path (for error context).

    Returns:
        Tuple[str, str, str, str]: Name, version, description, and requires-python.
    """
    name = _require_str(project, 'name', path)
    version = _require_str(project, 'version', path)
    description = _require_str(project, 'description', path)
    requires_python = _require_str(project, 'requires-python', path)
    return name, version, description, requires_python


def _render_readme_line(readme: object, path: Path) -> str:
    """Render the project readme line.

    Args:
        readme (object): Raw readme value.
        path (Path): Pyproject file path (for error context).

    Returns:
        str: TOML readme line.

    Raises:
        TypeError: If the readme value is invalid.
    """
    if isinstance(readme, dict):
        if 'file' not in readme or 'content-type' not in readme:
            raise TypeError(f'Invalid project.readme in {path}')
        file_raw = readme['file']
        content_type_raw = readme['content-type']
        if (
            not isinstance(file_raw, str)
            or not file_raw.strip()
            or not isinstance(content_type_raw, str)
            or not content_type_raw.strip()
        ):
            raise TypeError(f'Invalid project.readme in {path}')
        file_value = _toml_str(file_raw.strip())
        content_type = _toml_str(content_type_raw.strip())
        return f'readme = {{ file = {file_value}, content-type = {content_type} }}'
    if isinstance(readme, str) and readme:
        return f'readme = {_toml_str(readme)}'
    raise TypeError(f'Invalid project.readme in {path}')


def _render_license_line(license_value: object, path: Path) -> str:
    """Render the project license line.

    Args:
        license_value (object): Raw license value.
        path (Path): Pyproject file path (for error context).

    Returns:
        str: TOML license line.

    Raises:
        TypeError: If the license value is invalid.
    """
    if isinstance(license_value, dict):
        if 'text' not in license_value:
            raise TypeError(f'Invalid project.license in {path}')
        text_value = license_value['text']
        if not isinstance(text_value, str) or not text_value.strip():
            raise TypeError(f'Invalid project.license in {path}')
        return f'license = {{ text = {_toml_str(text_value.strip())} }}'
    if isinstance(license_value, str):
        return f'license = {_toml_str(license_value)}'
    raise TypeError(f'Invalid project.license in {path}')


def _render_build_system(data: Mapping[str, object], path: Path) -> List[str]:
    """Render the build-system section.

    Args:
        data (Mapping[str, object]): Pyproject payload.
        path (Path): Pyproject file path (for error context).

    Returns:
        List[str]: TOML lines for the build-system section.

    Raises:
        TypeError: If build-system fields are missing or invalid.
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
        project (Mapping[str, object]): Project table mapping.
        path (Path): Pyproject file path (for error context).
        name (str): Project name.
        version (str): Project version.
        description (str): Project description.
        requires_python (str): Python requirement.

    Returns:
        List[str]: TOML lines for project metadata.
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
        name (str): Package name.
        project (Mapping[str, object]): Project table mapping.
        internal_order (Sequence[str]): Internal package order.
        path (Path): Pyproject file path (for error context).

    Returns:
        List[str]: TOML lines for dependencies.

    Raises:
        TypeError: If the dependencies list is invalid.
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
        project (Mapping[str, object]): Project table mapping.
        path (Path): Pyproject file path (for error context).

    Returns:
        List[str]: TOML lines for scripts.

    Raises:
        TypeError: If the scripts table is invalid.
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
        name (str): Package name.
        project (Mapping[str, object]): Project table mapping.
        path (Path): Pyproject file path (for error context).

    Returns:
        List[str]: TOML lines for optional dependencies.

    Raises:
        TypeError: If the optional-dependencies table is invalid.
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
        data (Mapping[str, object]): Pyproject payload.
        path (Path): Pyproject file path (for error context).

    Returns:
        List[str]: TOML lines for build tool configuration.

    Raises:
        TypeError: If build tool fields are missing or invalid.
    """
    lines: List[str] = []
    lines.extend(_major('Build Tool Configuration'))
    lines.append('[tool.hatch.build.targets.wheel]')
    tool = data.get('tool')
    if not isinstance(tool, Mapping):
        raise TypeError(f'Missing [tool] table in {path}')
    hatch = tool.get('hatch')
    if not isinstance(hatch, Mapping):
        raise TypeError(f'Missing [tool.hatch] table in {path}')
    build = hatch.get('build')
    if not isinstance(build, Mapping):
        raise TypeError(f'Missing [tool.hatch.build] table in {path}')
    targets = build.get('targets')
    if not isinstance(targets, Mapping):
        raise TypeError(f'Missing [tool.hatch.build.targets] table in {path}')
    wheel = targets.get('wheel')
    if not isinstance(wheel, Mapping):
        raise TypeError(f'Missing [tool.hatch.build.targets.wheel] table in {path}')
    if 'include' not in wheel or 'sources' not in wheel:
        raise TypeError(f'Missing wheel.include/wheel.sources in {path}')
    include = wheel['include']
    sources = wheel['sources']
    if not isinstance(include, list) or not all(isinstance(item, str) for item in include):
        raise TypeError(f'Invalid wheel.include in {path}')
    if not isinstance(sources, list) or not all(isinstance(item, str) for item in sources):
        raise TypeError(f'Invalid wheel.sources in {path}')
    lines.append(f'include = {json.dumps(include, ensure_ascii=True)}')
    lines.append(f'sources = {json.dumps(sources, ensure_ascii=True)}')
    return lines
