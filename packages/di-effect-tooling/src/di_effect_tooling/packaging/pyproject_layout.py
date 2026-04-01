"""Pyproject layout normalization helpers.

Responsibility: Normalize pyproject.toml ordering for tooling and policy checks.
Usage: Call render_pyproject/load_ecosystem_order in packaging scripts.
Boundary: Reads pyproject and docs; no build execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.packages import (
    iter_package_pyprojects as iter_package_pyprojects_source,
)
from di_effect_tooling.repo.root import repo_root

from ._pyproject_layout_render import _render_build_system
from ._pyproject_layout_render import _render_build_tool_section
from ._pyproject_layout_render import _render_dependencies_section
from ._pyproject_layout_render import _render_optional_section
from ._pyproject_layout_render import _render_project_metadata
from ._pyproject_layout_render import _render_scripts_section
from ._pyproject_layout_support import _project_core_fields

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
    return iter_package_pyprojects_source(root)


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
