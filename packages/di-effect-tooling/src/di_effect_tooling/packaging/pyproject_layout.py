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
        root (Optional[Path]): Value for `root`.

    Returns:
        Iterable[Path]: Computed result.
    """
    return _iter_package_pyprojects(root)


def load_ecosystem_order(root: Optional[Path] = None) -> List[str]:
    """Load package order from the ecosystem plan document.

    Args:
        root (Optional[Path]): Value for `root`.

    Returns:
        List[str]: Computed result.
    """
    base = root or repo_root()
    plan_path = base / 'docs' / 'ssot' / 'planning' / '00' / '01-ecosystem-plan.md'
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
        path (Path): Value for `path`.
        internal_order (Sequence[str]): Value for `internal_order`.

    Returns:
        str: Computed result.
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
        path (Path): Value for `path`.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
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
        data (Mapping[str, object]): Value for `data`.
        path (Path): Value for `path`.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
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
        project (Mapping[str, object]): Value for `project`.
        key (str): Value for `key`.
        path (Path): Value for `path`.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    if key not in project:
        raise ValueError(f'Missing project.{key} in {path}')
    return project[key]


def _require_str(project: Mapping[str, object], key: str, path: Path) -> str:
    """Require a non-empty string in the project table.

    Args:
        project (Mapping[str, object]): Value for `project`.
        key (str): Value for `key`.
        path (Path): Value for `path`.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    value = _require_mapping_key(project, key, path)
    if not isinstance(value, str) or not value:
        raise ValueError(f'Missing or invalid project.{key} in {path}')
    return value


def _require_nested_mapping(
    mapping: Mapping[str, object],
    key: str,
    path: Path,
    *,
    table: str,
) -> Mapping[str, object]:
    """Return one required nested mapping.

    Args:
        mapping (Mapping[str, object]): Value for `mapping`.
        key (str): Value for `key`.
        path (Path): Value for `path`.
        table (str): Value for `table`.

    Returns:
        Mapping[str, object]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    value = mapping.get(key)
    if not isinstance(value, Mapping):
        raise TypeError(f'Missing [{table}] table in {path}')
    return value


def _require_string_list(value: object, *, label: str, path: Path) -> List[str]:
    """Return one validated list of strings.

    Args:
        value (object): Value for `value`.
        label (str): Value for `label`.
        path (Path): Value for `path`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(f'Invalid {label} in {path}')
    return list(value)


def _require_string_mapping(
    value: object,
    *,
    label: str,
    path: Path,
) -> Mapping[str, str]:
    """Return one validated string-to-string mapping.

    Args:
        value (object): Value for `value`.
        label (str): Value for `label`.
        path (Path): Value for `path`.

    Returns:
        Mapping[str, str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(value, Mapping) or not all(
        isinstance(key, str) and isinstance(item, str) for key, item in value.items()
    ):
        raise TypeError(f'Invalid {label} in {path}')
    return value


def _load_build_target_tables(
    data: Mapping[str, object],
    path: Path,
) -> Tuple[Mapping[str, object], Mapping[str, object]]:
    """Return validated wheel and sdist build target tables.

    Args:
        data (Mapping[str, object]): Value for `data`.
        path (Path): Value for `path`.

    Returns:
        Tuple[Mapping[str, object], Mapping[str, object]]: Computed result.
    """
    tool = _require_nested_mapping(data, 'tool', path, table='tool')
    hatch = _require_nested_mapping(tool, 'hatch', path, table='tool.hatch')
    build = _require_nested_mapping(hatch, 'build', path, table='tool.hatch.build')
    targets = _require_nested_mapping(
        build,
        'targets',
        path,
        table='tool.hatch.build.targets',
    )
    wheel = _require_nested_mapping(
        targets,
        'wheel',
        path,
        table='tool.hatch.build.targets.wheel',
    )
    sdist = _require_nested_mapping(
        targets,
        'sdist',
        path,
        table='tool.hatch.build.targets.sdist',
    )
    return wheel, sdist


def _render_force_include_section(
    lines: List[str],
    *,
    heading: str,
    values: Mapping[str, str],
) -> None:
    """Append one force-include table to rendered lines.

    Args:
        lines (List[str]): Value for `lines`.
        heading (str): Value for `heading`.
        values (Mapping[str, str]): Value for `values`.
    """
    lines.append(heading)
    for key, value in values.items():
        lines.append(
            f'{json.dumps(key, ensure_ascii=True)} = {json.dumps(value, ensure_ascii=True)}'
        )
    lines.append('')


def _toml_str(value: str) -> str:
    """Return a TOML-safe string literal.

    Args:
        value (str): Value for `value`.

    Returns:
        str: Computed result.
    """
    return json.dumps(value, ensure_ascii=True)


def _major(title: str) -> List[str]:
    """Return a major section divider block.

    Args:
        title (str): Value for `title`.

    Returns:
        List[str]: Computed result.
    """
    return [MAJOR_DIVIDER, f'# {title}', MAJOR_DIVIDER]


def _minor(title: str, indent: int = 0) -> List[str]:
    """Return a minor section divider block.

    Args:
        title (str): Value for `title`.
        indent (int): Value for `indent`.

    Returns:
        List[str]: Computed result.
    """
    prefix = ' ' * indent
    return [f'{prefix}{MINOR_DIVIDER}', f'{prefix}# {title}', f'{prefix}{MINOR_DIVIDER}']


def _format_authors(authors: object) -> List[str]:  # noqa: C901
    """Format author entries for TOML output.

    Args:
        authors (object): Value for `authors`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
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
        deps (Sequence[str]): Value for `deps`.
        names (Sequence[str]): Value for `names`.

    Returns:
        Tuple[List[str], List[str]]: Computed result.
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
        deps (Sequence[str]): Value for `deps`.

    Returns:
        List[str]: Computed result.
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
        dep (str): Value for `dep`.

    Returns:
        str: Computed result.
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
        deps (Sequence[str]): Value for `deps`.

    Returns:
        List[str]: Computed result.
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
        items (Sequence[str]): Value for `items`.

    Returns:
        List[str]: Computed result.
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
        deps (Sequence[str]): Value for `deps`.
        order (Sequence[str]): Value for `order`.

    Returns:
        List[str]: Computed result.
    """
    index = {name: idx for idx, name in enumerate(order)}

    def sort_key(dep: str) -> Tuple[int, str, str]:
        """Return the stable ordering key for an internal dependency.

        Args:
            dep (str): Dependency requirement string.

        Returns:
            Tuple[int, str, str]: Order index, normalized name, and raw requirement.
        """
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
        package (str): Value for `package`.
        deps (Sequence[str]): Value for `deps`.
        internal_order (Sequence[str]): Value for `internal_order`.

    Returns:
        List[str]: Computed result.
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
        scripts (Mapping[str, object]): Value for `scripts`.

    Returns:
        List[str]: Computed result.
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
        package (str): Value for `package`.
        optional_deps (Mapping[str, object]): Value for `optional_deps`.

    Returns:
        List[str]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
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
        project (Mapping[str, object]): Value for `project`.
        path (Path): Value for `path`.

    Returns:
        Tuple[str, str, str, str]: Computed result.
    """
    name = _require_str(project, 'name', path)
    version = _require_str(project, 'version', path)
    description = _require_str(project, 'description', path)
    requires_python = _require_str(project, 'requires-python', path)
    return name, version, description, requires_python


def _render_readme_line(readme: object, path: Path) -> str:
    """Render the project readme line.

    Args:
        readme (object): Value for `readme`.
        path (Path): Value for `path`.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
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
        license_value (object): Value for `license_value`.
        path (Path): Value for `path`.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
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
