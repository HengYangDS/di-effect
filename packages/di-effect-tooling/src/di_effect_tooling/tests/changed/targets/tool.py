"""Changed-scope tool target mapping helpers.

Responsibility: map tool surface edits to precise and fallback changed-scope test targets.
Usage: import from changed-scope selection modules that need tool-aware target inference.
Boundary: tool target mapping only; dependency graph construction lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.tests.changed.common import unique_existing_paths
from di_effect_tooling.tests.changed.python_dependencies import _collect_reverse_dependency_targets
from di_effect_tooling.tests.changed.python_dependencies import (
    _dependency_nodes_from_relative_paths,
)
from di_effect_tooling.tests.changed.python_dependencies import _PythonDependencyNode
from di_effect_tooling.tests.changed.python_dependencies import _reverse_dependency_graph
from di_effect_tooling.tests.changed.python_dependencies import _scan_python_paths

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_TOOL_ROOT = Path('packages') / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'tools'
_TOOL_TESTS_ROOT = Path('tests') / 'unit' / 'di_effect_tooling' / 'tools'
_TOOL_DEPENDENCY_SCAN_ROOTS = (
    _PACKAGE_TOOL_ROOT,
    _TOOL_TESTS_ROOT,
)
_ORCHESTRATION_PROJECTION_ONLY_TEST = _TOOL_TESTS_ROOT / 'orchestration' / 'test_projection_only.py'
_TOOL_NAMESPACE_PARTS_MIN = 2
_ORCHESTRATION_TOOL_SURFACE_PREFIXES = (
    f'{_PACKAGE_TOOL_ROOT.as_posix()}/airflow/workflows/',
    f'{_PACKAGE_TOOL_ROOT.as_posix()}/dagster/workflows/',
    f'{_PACKAGE_TOOL_ROOT.as_posix()}/dolphinscheduler/workflows/',
    f'{_PACKAGE_TOOL_ROOT.as_posix()}/prefect/workflows/',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_tool_test_files(root: Path, path: str) -> List[Path]:
    selected: List[Path] = []
    selected.extend(_collect_mirrored_tool_tests(root, path))
    selected.extend(_collect_tool_namespace_tests(root, path))
    selected.extend(_collect_dependency_test_files(root, path))
    selected.extend(_collect_orchestration_projection_tests(root, path))
    return unique_existing_paths(selected)


def _map_tool_tests(root: Path, path: str) -> List[Path]:
    tool_parts = _tool_python_parts(path)
    if not tool_parts:
        return []
    test_root = root / _TOOL_TESTS_ROOT
    if not test_root.exists():
        return []
    if len(tool_parts) > 1:
        tool_root = test_root / tool_parts[1]
        if tool_root.exists():
            return [tool_root]
    return [test_root]


def _collect_mirrored_tool_tests(root: Path, path: str) -> List[Path]:
    tool_parts = _tool_python_parts(path)
    if len(tool_parts) < _TOOL_NAMESPACE_PARTS_MIN:
        return []
    basename = tool_parts[-1]
    if basename == '__init__':
        return []
    namespace_dir = _tool_namespace_test_dir(root, path)
    if namespace_dir is None:
        return []
    selected: List[Path] = []
    joined_stem = '_'.join(tool_parts[1:])
    candidates = [namespace_dir / f'test_{basename}.py']
    if joined_stem and joined_stem != basename:
        candidates.append(root / _TOOL_TESTS_ROOT / f'test_{joined_stem}.py')
    for candidate in candidates:
        if candidate.exists():
            selected.append(candidate)
    return unique_existing_paths(selected)


def _collect_tool_namespace_tests(root: Path, path: str) -> List[Path]:
    if Path(path).stem != '__init__':
        return []
    namespace_dir = _tool_namespace_test_dir(root, path)
    if namespace_dir is None or not namespace_dir.is_dir():
        return []
    return unique_existing_paths(
        path for path in sorted(namespace_dir.glob('test_*.py')) if path.is_file()
    )


def _collect_orchestration_projection_tests(root: Path, path: str) -> List[Path]:
    if not any(path.startswith(prefix) for prefix in _ORCHESTRATION_TOOL_SURFACE_PREFIXES):
        return []
    candidate = root / _ORCHESTRATION_PROJECTION_ONLY_TEST
    return [candidate] if candidate.exists() else []


def _tool_python_parts(path: str) -> List[str]:
    if not path.endswith('.py'):
        return []
    normalized = Path(path).with_suffix('')
    package_prefix = _PACKAGE_TOOL_ROOT.parts
    parts = normalized.parts
    if parts[: len(package_prefix)] == package_prefix:
        return ['tools', *parts[len(package_prefix) :]]
    return []


def _tool_namespace_test_dir(root: Path, path: str) -> Optional[Path]:
    parts = _tool_python_parts(path)
    if len(parts) < _TOOL_NAMESPACE_PARTS_MIN or parts[0] != 'tools':
        return None
    namespace_parts = parts[1:-1]
    return root / _TOOL_TESTS_ROOT / Path(*namespace_parts)


@lru_cache(maxsize=None)
def _tool_dependency_nodes(root: Path) -> Tuple[_PythonDependencyNode, ...]:
    relative_paths = _scan_python_paths(root, _TOOL_DEPENDENCY_SCAN_ROOTS)
    return _dependency_nodes_from_relative_paths(relative_paths)


@lru_cache(maxsize=None)
def _reverse_tool_dependency_graph(root: Path) -> Dict[str, Tuple[str, ...]]:
    return _reverse_dependency_graph(root, nodes=_tool_dependency_nodes(root))


def _collect_dependency_test_files(root: Path, path: str) -> List[Path]:
    if not _tool_python_parts(path):
        return []
    return _collect_reverse_dependency_targets(
        root,
        changed_path=path,
        reverse_graph=_reverse_tool_dependency_graph(root),
        include_path=_is_tool_test_file,
    )


def _is_tool_test_file(path: str) -> bool:
    normalized = str(path or '').strip()
    if not normalized.startswith(_TOOL_TESTS_ROOT.as_posix() + '/'):
        return False
    candidate = Path(normalized)
    return candidate.suffix == '.py' and candidate.name.startswith('test_')
