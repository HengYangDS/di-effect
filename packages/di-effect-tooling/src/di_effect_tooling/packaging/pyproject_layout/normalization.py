"""Pyproject layout normalization surface.

Responsibility: normalize pyproject.toml ordering for tooling and policy checks.
Usage: call `render_pyproject` or `load_ecosystem_order` in packaging workflows.
Boundary: reads pyproject, package topology policy, and docs; no build execution.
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

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_order
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

from .formatting import _project_core_fields
from .rendering import render_build_system
from .rendering import render_build_tool_section
from .rendering import render_dependencies_section
from .rendering import render_optional_section
from .rendering import render_project_metadata
from .rendering import render_scripts_section

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_INTERNAL_ORDER = list(load_package_topology_order())

# ============================================================================
# Public API
# ============================================================================


def load_ecosystem_order(root: Optional[Path] = None) -> List[str]:
    """Load package order from the ecosystem plan document."""
    base = root or repo_root()
    default_order = list(load_package_topology_order(base))
    plan_path = base / 'docs' / 'ssot' / 'planning' / '00' / '01-ecosystem-plan.md'
    order: List[str] = []
    if plan_path.exists():
        lines = read_lines(plan_path, encoding='utf-8')
        for name in _iter_package_table_rows(lines):
            if name.startswith('di-effect-') and name not in order:
                order.append(name)
    return _merge_plan_order(order, default_order=default_order)


def render_pyproject(path: Path, internal_order: Sequence[str]) -> str:
    """Render a normalized pyproject.toml payload."""
    data = _load_toml(path)
    project = _project_table(data, path)
    name, version, description, requires_python = _project_core_fields(project, path)

    lines: List[str] = []
    lines.extend(render_build_system(data, path))
    lines.extend(
        render_project_metadata(
            project,
            path,
            name=name,
            version=version,
            description=description,
            requires_python=requires_python,
        )
    )
    lines.extend(render_dependencies_section(name, project, internal_order, path))
    lines.extend(render_scripts_section(project, path))
    lines.extend(render_optional_section(name, project, path))
    lines.extend(render_build_tool_section(data, path))

    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _load_toml(path: Path) -> Dict[str, object]:
    """Load TOML data from a file."""
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        message = f'Failed to parse {path}: {exc}'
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


def _merge_plan_order(
    plan_order: Sequence[str],
    *,
    default_order: Optional[Sequence[str]] = None,
) -> List[str]:
    canonical_order = list(default_order or _DEFAULT_INTERNAL_ORDER)
    if not plan_order:
        return canonical_order
    order = list(plan_order)
    default_index = {name: idx for idx, name in enumerate(canonical_order)}
    existing_names = set(order)
    for name in canonical_order:
        if name in existing_names:
            continue
        insert_at = _merge_insert_index(order, name, default_index)
        order.insert(insert_at, name)
        existing_names.add(name)
    return order


def _merge_insert_index(
    order: Sequence[str],
    name: str,
    default_index: Mapping[str, int],
) -> int:
    next_known = _next_canonical_position(order, name, default_index)
    if next_known is not None:
        return next_known
    return _append_after_last_known(order, default_index)


def _next_canonical_position(
    order: Sequence[str],
    name: str,
    default_index: Mapping[str, int],
) -> Optional[int]:
    target_index = default_index[name]
    for idx, existing in enumerate(order):
        existing_index = default_index.get(existing)
        if existing_index is None:
            continue
        if existing_index > target_index:
            return idx
    return None


def _append_after_last_known(
    order: Sequence[str],
    default_index: Mapping[str, int],
) -> int:
    for idx in range(len(order) - 1, -1, -1):
        if order[idx] in default_index:
            return idx + 1
    return len(order)


def _project_table(data: Mapping[str, object], path: Path) -> Dict[str, object]:
    """Return the project table from a pyproject payload."""
    if 'project' not in data:
        raise TypeError(f'Missing [project] table in {path}')
    project = data['project']
    if not isinstance(project, Mapping):
        raise TypeError(f'Missing [project] table in {path}')
    return mapping_or_empty(project)
