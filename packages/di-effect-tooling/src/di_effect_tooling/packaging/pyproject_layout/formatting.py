"""Pyproject layout rendering support helpers.

Responsibility: Provide private formatting and validation helpers for pyproject layout rendering.
Usage: Imported by packaging pyproject layout modules only.
Boundary: Pure normalization/render helpers; no filesystem reads or writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_MAJOR_DIVIDER = '# =============================================================================='
_MINOR_DIVIDER = '# ---------------------------------------------------------------------------'
_MIN_VARIANTS = 2
_RUNTIME_GROUPS = [
    ('Foundation (Type System + Metadata)', ['attrs', 'typing-extensions', 'packaging']),
    ('Immutable Data', ['pyrsistent']),
    ('Plugin/Runtime', ['pluggy', 'lazy-object-proxy']),
    ('Caching/Resilience', ['cachetools', 'tenacity']),
    ('CLI Runtime', ['click', 'typer']),
    ('Schema Validation', ['jsonschema']),
    ('Local HTTP Runtime', ['fastapi', 'uvicorn']),
    ('Test Runtime', ['pytest']),
]
_COMPAT_GROUPS = [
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
# Private Helpers
# ============================================================================


def _require_mapping_key(project: Mapping[str, object], key: str, path: Path) -> object:
    """Require presence of a key in a mapping."""
    if key not in project:
        raise ValueError(f'Missing project.{key} in {path}')
    return project[key]


def _require_str(project: Mapping[str, object], key: str, path: Path) -> str:
    """Require a non-empty string in the project table."""
    value = _require_mapping_key(project, key, path)
    if not isinstance(value, str) or not value:
        raise ValueError(f'Missing or invalid project.{key} in {path}')
    return value


def _require_string_list(value: object, *, label: str, path: Path) -> List[str]:
    """Return one validated list of strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(f'Invalid {label} in {path}')
    return [str(item) for item in value]


def _require_string_mapping(
    value: object,
    *,
    label: str,
    path: Path,
) -> Mapping[str, str]:
    """Return one validated string-to-string mapping."""
    if not isinstance(value, Mapping) or not all(
        isinstance(key, str) and isinstance(item, str) for key, item in value.items()
    ):
        raise TypeError(f'Invalid {label} in {path}')
    return {str(key): str(item) for key, item in value.items()}


def _load_build_target_tables(
    data: Mapping[str, object],
    path: Path,
) -> Tuple[Mapping[str, object], Mapping[str, object]]:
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
    lines.append(heading)
    for key, value in values.items():
        lines.append(
            f'{json.dumps(key, ensure_ascii=True)} = {json.dumps(value, ensure_ascii=True)}'
        )
    lines.append('')


def _toml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def _major(title: str) -> List[str]:
    return [_MAJOR_DIVIDER, f'# {title}', _MAJOR_DIVIDER]


def _minor(title: str, indent: int = 0) -> List[str]:
    prefix = ' ' * indent
    return [f'{prefix}{_MINOR_DIVIDER}', f'{prefix}# {title}', f'{prefix}{_MINOR_DIVIDER}']


def _format_authors(authors: object) -> List[str]:  # noqa: C901
    """Format author entries for TOML output."""
    if not isinstance(authors, list):
        raise TypeError('project.authors must be a list of tables')
    fragments: List[str] = []
    for author in authors:
        if isinstance(author, Mapping):
            author_mapping = mapping_or_empty(author)
            if 'name' not in author_mapping:
                raise TypeError('project.authors entries must include non-empty name')
            raw_name = author_mapping['name']
            if not isinstance(raw_name, str) or not raw_name.strip():
                raise TypeError('project.authors entries must include non-empty name')
            name = _toml_str(raw_name.strip())
            if 'email' in author_mapping:
                email = author_mapping['email']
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
    buckets: Dict[str, List[str]] = {}
    for dep in deps:
        name = parse_requirement_name(dep) or ''
        buckets.setdefault(name, []).append(dep)
    ordered: List[str] = []
    for name in sorted(buckets):
        ordered.extend(_order_variants(buckets[name]))
    return ordered


def _variant_bias(dep: str) -> str:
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
    if len(deps) < _MIN_VARIANTS:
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
    index = {name: idx for idx, name in enumerate(order)}

    def sort_key(dep: str) -> Tuple[int, str, str]:
        """Return the stable ordering key for an internal dependency."""
        name = parse_requirement_name(dep) or dep
        return (index.get(name, len(index)), name, dep)

    return sorted(deps, key=sort_key)


def _format_dependencies(
    package: str,
    deps: Sequence[str],
    internal_order: Sequence[str],
) -> List[str]:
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

    group_defs = _COMPAT_GROUPS if package == 'di-effect-compat' else _RUNTIME_GROUPS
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
    lines = []
    lines.extend(_major('Entry Points - CLI Command Sources'))
    lines.append('[project.scripts]')
    for key in sorted(scripts.keys()):
        value = scripts[key]
        lines.append(f'{key} = {_toml_str(str(value))}')
    return lines


def _format_optional(package: str, optional_deps: Mapping[str, object]) -> List[str]:
    """Format optional dependency sections."""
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
            item_values = [str(item) for item in items]
            lines.append(f'{extra} = [')
            for item in _order_optional_items(item_values):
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
    name = _require_str(project, 'name', path)
    version = _require_str(project, 'version', path)
    description = _require_str(project, 'description', path)
    requires_python = _require_str(project, 'requires-python', path)
    return name, version, description, requires_python


def _render_readme_line(readme: object, path: Path) -> str:
    """Render the project readme line."""
    if isinstance(readme, Mapping):
        readme_mapping = mapping_or_empty(readme)
        if 'file' not in readme_mapping or 'content-type' not in readme_mapping:
            raise TypeError(f'Invalid project.readme in {path}')
        file_raw = readme_mapping['file']
        content_type_raw = readme_mapping['content-type']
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
    """Render the project license line."""
    if isinstance(license_value, Mapping):
        license_mapping = mapping_or_empty(license_value)
        if 'text' not in license_mapping:
            raise TypeError(f'Invalid project.license in {path}')
        text_value = license_mapping['text']
        if not isinstance(text_value, str) or not text_value.strip():
            raise TypeError(f'Invalid project.license in {path}')
        return f'license = {{ text = {_toml_str(text_value.strip())} }}'
    if isinstance(license_value, str):
        return f'license = {_toml_str(license_value)}'
    raise TypeError(f'Invalid project.license in {path}')


def _require_nested_mapping(
    mapping: Mapping[str, object],
    key: str,
    path: Path,
    *,
    table: str,
) -> Mapping[str, object]:
    """Return one required nested mapping."""
    value = mapping.get(key)
    if not isinstance(value, Mapping):
        raise TypeError(f'Missing [{table}] table in {path}')
    return mapping_or_empty(value)
