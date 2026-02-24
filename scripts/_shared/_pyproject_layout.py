"""Shared helpers for pyproject.toml layout normalization."""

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

from ._script_utils import packages_root
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from ._script_utils import repo_root

# ============================================================================
# Config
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
    packages_dir = packages_root(root)
    if not packages_dir.exists():
        return []
    return sorted(packages_dir.glob('*/pyproject.toml'))


def load_ecosystem_order(root: Optional[Path] = None) -> List[str]:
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
    data = _load_toml(path)
    project = _project_table(data, path)
    name, version, description, requires_python = _project_core_fields(project, path)

    lines: List[str] = []
    lines.extend(_render_build_system(data))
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
    lines.extend(_render_build_tool_section(data))

    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Helpers
# ============================================================================


def _load_toml(path: Path) -> Dict[str, object]:
    """Load TOML."""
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


def _merge_plan_order(plan_order: Sequence[str]) -> List[str]:  # noqa: C901 - explicit precedence handling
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
    """Return project table."""
    project = data.get('project')
    if not isinstance(project, dict):
        raise TypeError(f'Missing [project] table in {path}')
    return project


def _require_str(project: Mapping[str, object], key: str, path: Path) -> str:
    """Require str."""
    value = project.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f'Missing or invalid project.{key} in {path}')
    return value


def _toml_str(value: str) -> str:
    """Return TOML str."""
    return json.dumps(value, ensure_ascii=True)


def _major(title: str) -> List[str]:
    """Return major."""
    return [MAJOR_DIVIDER, f'# {title}', MAJOR_DIVIDER]


def _minor(title: str, indent: int = 0) -> List[str]:
    """Return minor."""
    prefix = ' ' * indent
    return [f'{prefix}{MINOR_DIVIDER}', f'{prefix}# {title}', f'{prefix}{MINOR_DIVIDER}']


def _format_authors(authors: object) -> List[str]:
    """Format authors."""
    if not isinstance(authors, list):
        raise TypeError('project.authors must be a list of tables')
    lines = ['authors = [']
    for author in authors:
        if isinstance(author, dict):
            name = _toml_str(str(author.get('name', '')))
            email = author.get('email')
            if email:
                email_val = _toml_str(str(email))
                lines.append(f'  {{ name = {name}, email = {email_val} }}')
            else:
                lines.append(f'  {{ name = {name} }}')
        else:
            lines.append(f'  {{ name = {_toml_str(str(author))} }}')
    lines.append(']')
    return lines


def _collect_group(deps: Sequence[str], names: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Return collect group."""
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
    """Return group other."""
    buckets: Dict[str, List[str]] = {}
    for dep in deps:
        name = parse_requirement_name(dep) or ''
        buckets.setdefault(name, []).append(dep)
    ordered: List[str] = []
    for name in sorted(buckets):
        ordered.extend(_order_variants(buckets[name]))
    return ordered


def _variant_bias(dep: str) -> str:
    """Return variant bias."""
    if ';' not in dep:
        return 'none'
    marker = dep.split(';', 1)[1].strip()
    if 'python_version' not in marker and 'python_full_version' not in marker:
        return 'other'
    if re.search(r'python_(full_)?version\s*<', marker):
        return 'legacy'
    if re.search(r'python_(full_)?version\s*[>]=?', marker):
        return 'modern'
    return 'other'


def _order_variants(deps: Sequence[str]) -> List[str]:
    """Return order variants."""
    if len(deps) < MIN_VARIANTS:
        return list(deps)
    biases = [_variant_bias(dep) for dep in deps]
    if (
        'modern' in biases
        and 'legacy' in biases
        and all(bias in ('modern', 'legacy') for bias in biases)
    ):
        legacy = [dep for dep, bias in zip(deps, biases) if bias == 'legacy']
        modern = [dep for dep, bias in zip(deps, biases) if bias == 'modern']
        return legacy + modern
    return list(deps)


def _order_optional_items(items: Sequence[str]) -> List[str]:
    """Order optional items by first-seen name and legacy-first variants."""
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
    """Normalize internal."""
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
    """Format dependencies."""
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
    """Format scripts."""
    lines = []
    lines.extend(_major('Entry Points - CLI Scripts'))
    lines.append('[project.scripts]')
    for key in sorted(scripts.keys()):
        value = scripts[key]
        lines.append(f'{key} = {_toml_str(str(value))}')
    return lines


def _format_optional(package: str, optional_deps: Mapping[str, object]) -> List[str]:
    """Format optional."""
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
            items = optional_deps.get(extra) or []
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
    """Return project core fields."""
    name = _require_str(project, 'name', path)
    version = _require_str(project, 'version', path)
    description = _require_str(project, 'description', path)
    requires_python = _require_str(project, 'requires-python', path)
    return name, version, description, requires_python


def _render_readme_line(readme: object, path: Path) -> str:
    """Render readme line."""
    if isinstance(readme, dict):
        file_value = _toml_str(str(readme.get('file', 'README.md')))
        content_type = _toml_str(str(readme.get('content-type', 'text/markdown')))
        return f'readme = {{ file = {file_value}, content-type = {content_type} }}'
    if isinstance(readme, str):
        return f'readme = {_toml_str(readme)}'
    raise TypeError(f'Invalid project.readme in {path}')


def _render_license_line(license_value: object, path: Path) -> str:
    """Render license line."""
    if isinstance(license_value, dict) and 'text' in license_value:
        text_value = license_value.get('text')
        return f'license = {{ text = {_toml_str(str(text_value))} }}'
    if isinstance(license_value, str):
        return f'license = {_toml_str(license_value)}'
    raise TypeError(f'Invalid project.license in {path}')


def _render_build_system(data: Mapping[str, object]) -> List[str]:
    """Render build system."""
    lines: List[str] = []
    lines.extend(_major('Build System Configuration'))
    lines.append('[build-system]')
    build_system = data.get('build-system', {})
    requires = build_system.get('requires', ['hatchling'])
    backend = build_system.get('build-backend', 'hatchling.build')
    lines.append(f'requires = {json.dumps(requires, ensure_ascii=True)}')
    lines.append(f'build-backend = {_toml_str(str(backend))}')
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
    """Render project metadata."""
    lines: List[str] = []
    lines.extend(_major('Project Metadata'))
    lines.append('[project]')
    lines.append(f'name = {_toml_str(name)}')
    lines.append(f'version = {_toml_str(version)}')
    lines.append(f'description = {_toml_str(description)}')
    lines.append(_render_readme_line(project.get('readme'), path))
    lines.append(f'requires-python = {_toml_str(requires_python)}')
    lines.append(_render_license_line(project.get('license'), path))
    lines.extend(_format_authors(project.get('authors', [])))
    lines.append('')
    return lines


def _render_dependencies_section(
    name: str,
    project: Mapping[str, object],
    internal_order: Sequence[str],
    path: Path,
) -> List[str]:
    """Render dependencies section."""
    deps = project.get('dependencies') or []
    if not isinstance(deps, list):
        raise TypeError(f'Invalid project.dependencies in {path}')
    lines: List[str] = []
    lines.extend(_major('Runtime Dependencies'))
    lines.extend(_format_dependencies(name, deps, internal_order))
    lines.append('')
    return lines


def _render_scripts_section(project: Mapping[str, object], path: Path) -> List[str]:
    """Render scripts section."""
    scripts = project.get('scripts') or {}
    if not scripts:
        return []
    if not isinstance(scripts, dict):
        raise TypeError(f'Invalid project.scripts in {path}')
    lines = []
    lines.extend(_format_scripts(scripts))
    lines.append('')
    return lines


def _render_optional_section(name: str, project: Mapping[str, object], path: Path) -> List[str]:
    """Render optional section."""
    optional = project.get('optional-dependencies') or {}
    if not optional:
        return []
    if not isinstance(optional, dict):
        raise TypeError(f'Invalid project.optional-dependencies in {path}')
    lines = []
    lines.extend(_format_optional(name, optional))
    lines.append('')
    return lines


def _render_build_tool_section(data: Mapping[str, object]) -> List[str]:
    """Render build tool section."""
    lines: List[str] = []
    lines.extend(_major('Build Tool Configuration'))
    lines.append('[tool.hatch.build.targets.wheel]')
    wheel = (
        data.get('tool', {}).get('hatch', {}).get('build', {}).get('targets', {}).get('wheel', {})
    )
    include = wheel.get('include', [])
    sources = wheel.get('sources', [])
    lines.append(f'include = {json.dumps(include, ensure_ascii=True)}')
    lines.append(f'sources = {json.dumps(sources, ensure_ascii=True)}')
    return lines
