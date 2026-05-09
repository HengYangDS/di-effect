"""Changed-scope package target mapping helpers.

Responsibility: map package source edits to precise and fallback changed-scope test targets.
Usage: import from changed-scope selection modules that need package-aware target inference.
Boundary: package target mapping only; dependency graph construction lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise_cli_error
from di_effect_tooling.repo.layout.workspace import PACKAGES_DIRNAME
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.tests.changed.common import unique_existing_paths
from di_effect_tooling.tests.changed.python_dependencies import _collect_reverse_dependency_targets
from di_effect_tooling.tests.changed.python_dependencies import (
    _dependency_nodes_from_relative_paths,
)
from di_effect_tooling.tests.changed.python_dependencies import _make_dependency_node
from di_effect_tooling.tests.changed.python_dependencies import _module_name_from_package_source
from di_effect_tooling.tests.changed.python_dependencies import _PythonDependencyNode
from di_effect_tooling.tests.changed.python_dependencies import (
    _reverse_dependency_graph as _build_reverse_dependency_graph,
)
from di_effect_tooling.tests.changed.python_dependencies import _scan_python_paths

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_SOURCE_PARTS_MIN = 5
MODULE_TOKEN_PREVIEW_MIN = 2

# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=None)
def _package_test_records(root: Path) -> Tuple[PackageRecord, ...]:
    return tuple(
        collect_package_records_or_raise_cli_error(
            root=root,
            message_prefix='changed test package metadata load failed',
        )
    )


def _resolve_package_test_record(root: Path, package_token: str) -> Optional[PackageRecord]:
    normalized = str(package_token or '').strip().lower()
    if not normalized:
        return None
    for package in _package_test_records(root):
        if normalized in {package.name.lower(), package.directory_name.lower()}:
            return package
    return None


def _package_test_roots(root: Path, package_name: str) -> List[Path]:
    package = _resolve_package_test_record(root, package_name)
    if package is None:
        return []
    candidates = [
        root / 'tests' / 'unit' / package.module_name,
        root / 'tests' / 'property' / package.module_name,
    ]
    return [path for path in candidates if path.exists()]


def _package_test_context(root: Path, path: str) -> Tuple[str, Tuple[str, ...], List[str]]:
    parts = path.split('/')
    if len(parts) < PACKAGE_SOURCE_PARTS_MIN or parts[0] != PACKAGES_DIRNAME:
        return '', (), []
    package = _resolve_package_test_record(root, parts[1])
    if package is None:
        return parts[1], (), []
    try:
        src_index = parts.index('src')
    except ValueError:
        return package.name, (), []
    if src_index + 1 >= len(parts) or parts[src_index + 1] != package.module_name:
        return package.name, (), []
    module_parts = parts[src_index + 2 :]
    if not module_parts or not module_parts[-1].endswith('.py'):
        return package.name, (), []
    module_tokens = [*module_parts[:-1], Path(module_parts[-1]).stem]
    module_dirs = tuple(module_tokens[:-1])
    candidates = [module_tokens[-1], '_'.join(module_tokens)]
    if len(module_tokens) >= MODULE_TOKEN_PREVIEW_MIN:
        candidates.append('_'.join(module_tokens[-2:]))
    seen: Set[str] = set()
    normalized: List[str] = []
    for candidate in candidates:
        token = str(candidate).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return package.name, module_dirs, normalized


def _collect_package_test_files(root: Path, path: str) -> List[Path]:
    package_name, module_dirs, stems = _package_test_context(root, path)
    if not package_name or not stems:
        return []
    selected: List[Path] = []
    selected.extend(
        _collect_package_namespace_tests(
            root,
            package_name=package_name,
            module_dirs=module_dirs,
            source_path=path,
        )
    )
    for test_root in _package_test_roots(root, package_name):
        mirrored_root = test_root.joinpath(*module_dirs) if module_dirs else test_root
        for stem in stems:
            candidate_paths = [mirrored_root / f'test_{stem}.py']
            if mirrored_root != test_root:
                candidate_paths.append(test_root / f'test_{stem}.py')
            for candidate in candidate_paths:
                if candidate.exists():
                    selected.append(candidate)
    selected.extend(_collect_dependency_test_files(root, path))
    return unique_existing_paths(selected)


@lru_cache(maxsize=None)
def _dependency_nodes(root: Path) -> Tuple[_PythonDependencyNode, ...]:
    nodes: List[_PythonDependencyNode] = []
    seen_paths: Set[str] = set()

    for package in _package_test_records(root):
        source_root = root / PACKAGES_DIRNAME / package.directory_name / 'src' / package.module_name
        if not source_root.is_dir():
            continue
        for source_path in sorted(source_root.rglob('*.py')):
            rel_path = source_path.relative_to(root).as_posix()
            if rel_path in seen_paths:
                continue
            seen_paths.add(rel_path)
            nodes.append(
                _make_dependency_node(
                    rel_path=rel_path,
                    module_name=_module_name_from_package_source(
                        source_path,
                        source_root=source_root,
                        package_module_name=package.module_name,
                    ),
                )
            )

    for rel_path in _scan_python_paths(root, (Path('tests'), Path('tools'))):
        if rel_path in seen_paths:
            continue
        seen_paths.add(rel_path)
        nodes.extend(_dependency_nodes_from_relative_paths((rel_path,)))

    root_conftest = root / 'conftest.py'
    if root_conftest.is_file():
        rel_path = root_conftest.relative_to(root).as_posix()
        if rel_path not in seen_paths:
            nodes.append(
                _make_dependency_node(
                    rel_path=rel_path,
                    module_name='conftest',
                )
            )

    return tuple(sorted(nodes, key=lambda node: node.rel_path))


@lru_cache(maxsize=None)
def _reverse_package_dependency_graph(root: Path) -> Dict[str, Tuple[str, ...]]:
    return _build_reverse_dependency_graph(root, nodes=_dependency_nodes(root))


def _collect_dependency_test_files(root: Path, path: str) -> List[Path]:
    return _collect_reverse_dependency_targets(
        root,
        changed_path=path,
        reverse_graph=_reverse_package_dependency_graph(root),
        include_path=_is_precise_test_file,
    )


def _collect_package_namespace_tests(
    root: Path,
    *,
    package_name: str,
    module_dirs: Tuple[str, ...],
    source_path: str,
) -> List[Path]:
    if Path(source_path).stem != '__init__':
        return []
    selected: List[Path] = []
    for test_root in _package_test_roots(root, package_name):
        namespace_root = test_root.joinpath(*module_dirs) if module_dirs else test_root
        if not namespace_root.is_dir():
            continue
        selected.extend(path for path in sorted(namespace_root.glob('test_*.py')) if path.is_file())
    return unique_existing_paths(selected)


def _is_precise_test_file(path: str) -> bool:
    normalized = str(path or '').strip()
    if not normalized:
        return False
    if not normalized.startswith(('tests/unit/', 'tests/property/')):
        return False
    candidate = Path(normalized)
    return candidate.suffix == '.py' and candidate.name.startswith('test_')
