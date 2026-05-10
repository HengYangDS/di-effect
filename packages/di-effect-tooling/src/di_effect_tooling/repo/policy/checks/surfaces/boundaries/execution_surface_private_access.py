"""Execution-surface private-access issue collection.

Responsibility: collect execution-surface private-access policy findings across governed command and hook
surfaces.
Usage: import from package-owned CLI and focused policy tests.
Boundary: repository scanning and issue collection only; CLI/report emission lives in the package
CLI surface.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterator
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_existing_allowlist_entries
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_stale_allowlist_issues
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXCLUDE_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    is_execution_surface_private_access_package_entrypoint_path,
)
from di_effect_tooling.repo.python_ast.files import has_python_shebang
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Execution-surface private access'
SCAN_ROOTS = EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS
SCAN_SUFFIXES = EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(EXECUTION_SURFACE_PRIVATE_ACCESS_EXCLUDE_PATHS)
ALLOWED_PAIRS = frozenset(EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS)
FAIL_ON_STALE_ALLOWLIST = EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST
EXTENSIONLESS_PATHS = frozenset(EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS)
_GITHOOK_BOOTSTRAP_MODULE = '_hook.repo.loading'
_EXTENSIONLESS_SCAN_ROOTS = tuple(
    sorted({Path(item).parent for item in EXTENSIONLESS_PATHS}, key=lambda item: item.as_posix())
)
_PRIVATE_ACCESS_IMPORT_HINTS = (
    'from di_effect_tooling.repo.commands.',
    'import di_effect_tooling.repo.commands.',
    'from _',
    'import _',
)

# ============================================================================
# Public API
# ============================================================================


def collect_execution_surface_private_access_issues(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
) -> List[str]:
    """Collect policy violations from observed private-access pairs."""
    existing_allowed_pairs, issues = collect_existing_allowlist_entries(
        root,
        ALLOWED_PAIRS,
        resolve_entry_path=_pair_source_path,
        missing_issue=_render_missing_allowlist_pair_issue,
    )
    pairs, pair_issues = _collect_pairs(root, requested_paths)
    issues.extend(pair_issues)
    for pair in sorted(pairs):
        if pair in existing_allowed_pairs:
            continue
        issues.append(f'forbidden_private_access:{pair}')
    requested_sources = _requested_source_paths(root, requested_paths)
    issues.extend(
        collect_stale_allowlist_issues(
            existing_allowed_pairs,
            pairs,
            fail_on_stale_allowlist=FAIL_ON_STALE_ALLOWLIST,
            resolve_entry_path=_pair_source_path,
            stale_issue=_render_stale_allowlist_pair_issue,
            scope_paths=requested_sources,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _matches_scan_root(rel: str) -> bool:
    return any(rel == scan_root or rel.startswith(scan_root + '/') for scan_root in SCAN_ROOTS)


def _pair_source_path(pair: str) -> str:
    return pair.split('|', 1)[0].strip()


def _render_missing_allowlist_pair_issue(pair: str) -> str:
    return f'missing_allowlist_pair_path:{pair}'


def _render_stale_allowlist_pair_issue(pair: str) -> str:
    return f'stale_allowlist_pair:{pair}'


def _is_extensionless_scan_target(rel: str, path: Path) -> bool:
    return (
        rel in EXTENSIONLESS_PATHS
        and path.is_file()
        and not path.suffix
        and has_python_shebang(path)
    )


def _resolve_requested_scan_inputs(
    root: Path,
    requested_paths: Sequence[Path],
) -> Tuple[List[Path], List[Path]]:
    requested_files: List[Path] = []
    requested_roots: List[Path] = []
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        if not candidate.exists():
            continue
        if candidate.is_file():
            requested_files.append(candidate)
            continue
        try:
            requested_roots.append(candidate.relative_to(root))
        except ValueError:
            continue
    return requested_files, requested_roots


def _sorted_found_paths(found: Dict[str, Path]) -> List[Path]:
    return [found[key] for key in sorted(found)]


def _collect_requested_file_matches(
    root: Path,
    requested_files: Sequence[Path],
    *,
    predicate: Callable[[str, Path], bool],
) -> Dict[str, Path]:
    found: Dict[str, Path] = {}
    for candidate in requested_files:
        rel = relative_posix_path_or_empty(root, candidate)
        if rel and predicate(rel, candidate):
            found.setdefault(rel, candidate)
    return found


def _collect_extensionless_from_roots(
    root: Path,
    rel_roots: Sequence[Path],
) -> Dict[str, Path]:
    found: Dict[str, Path] = {}
    for rel_root in rel_roots:
        for path in iter_repo_python_paths(
            root,
            [rel_root],
            include_extensionless_roots=[rel_root],
        ):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or rel in EXCLUDE_PATHS or not _is_extensionless_scan_target(rel, path):
                continue
            found.setdefault(rel, path)
    return found


def _iter_extensionless_scan_paths(
    root: Path,
    requested_paths: Optional[Sequence[Path]],
) -> List[Path]:
    if not EXTENSIONLESS_PATHS or not _EXTENSIONLESS_SCAN_ROOTS:
        return []
    if not requested_paths:
        return _sorted_found_paths(
            _collect_extensionless_from_roots(root, _EXTENSIONLESS_SCAN_ROOTS)
        )
    requested_files, requested_roots = _resolve_requested_scan_inputs(root, requested_paths)
    found = _collect_requested_file_matches(
        root,
        requested_files,
        predicate=_is_extensionless_scan_target,
    )
    found.update(_collect_extensionless_from_roots(root, requested_roots))
    return _sorted_found_paths(found)


def _is_package_entrypoint_scan_target(rel: str, path: Path) -> bool:
    return (
        rel not in EXCLUDE_PATHS
        and path.is_file()
        and path.suffix == '.py'
        and is_execution_surface_private_access_package_entrypoint_path(rel)
    )


def _collect_package_entrypoints_from_roots(
    root: Path,
    rel_roots: Sequence[Path],
) -> Dict[str, Path]:
    found: Dict[str, Path] = {}
    for rel_root in rel_roots:
        for path in iter_repo_python_paths(root, [rel_root]):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or not _is_package_entrypoint_scan_target(rel, path):
                continue
            found.setdefault(rel, path)
    return found


def _iter_package_entrypoint_scan_paths(
    root: Path,
    requested_paths: Optional[Sequence[Path]],
) -> List[Path]:
    if requested_paths:
        requested_files, requested_roots = _resolve_requested_scan_inputs(root, requested_paths)
        found = _collect_requested_file_matches(
            root,
            requested_files,
            predicate=_is_package_entrypoint_scan_target,
        )
        found.update(_collect_package_entrypoints_from_roots(root, requested_roots))
        return _sorted_found_paths(found)
    packages_root = root / 'packages'
    if not packages_root.exists():
        return []
    return _sorted_found_paths(_collect_package_entrypoints_from_roots(root, [Path('packages')]))


def _is_direct_scan_target(rel: str, candidate: Path) -> bool:
    if not rel or rel in EXCLUDE_PATHS:
        return False
    if _is_extensionless_scan_target(rel, candidate):
        return True
    if _is_package_entrypoint_scan_target(rel, candidate):
        return True
    return _matches_scan_root(rel) and candidate.suffix in SCAN_SUFFIXES


def _collect_requested_root_scan_paths(
    root: Path,
    requested_roots: Sequence[Path],
) -> Dict[str, Path]:
    found: Dict[str, Path] = {}
    for rel_root in requested_roots:
        for path in iter_repo_paths_by_suffix(
            root, paths=[root / rel_root], suffixes=SCAN_SUFFIXES
        ):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or rel in EXCLUDE_PATHS or not _matches_scan_root(rel):
                continue
            found.setdefault(rel, path)
    return found


def _collect_default_scan_root_paths(root: Path) -> Dict[str, Path]:
    found: Dict[str, Path] = {}
    for rel_root in SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SCAN_SUFFIXES):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or rel in EXCLUDE_PATHS:
                continue
            found.setdefault(rel, path)
    return found


def _iter_scan_paths(root: Path, requested_paths: Optional[Sequence[Path]] = None) -> List[Path]:
    if requested_paths:
        requested_files, requested_roots = _resolve_requested_scan_inputs(root, requested_paths)
        found = _collect_requested_file_matches(
            root,
            requested_files,
            predicate=_is_direct_scan_target,
        )
        found.update(_collect_requested_root_scan_paths(root, requested_roots))
    else:
        found = _collect_default_scan_root_paths(root)
    for path in _iter_extensionless_scan_paths(root, requested_paths):
        rel = relative_posix_path_or_empty(root, path)
        if rel:
            found.setdefault(rel, path)
    for path in _iter_package_entrypoint_scan_paths(root, requested_paths):
        rel = relative_posix_path_or_empty(root, path)
        if rel:
            found.setdefault(rel, path)
    return _sorted_found_paths(found)


def _source_module_for_relpath(rel: str) -> Optional[str]:
    if not is_execution_surface_private_access_package_entrypoint_path(rel):
        return None
    parts = Path(rel).parts
    src_index = parts.index('src')
    module_parts = parts[src_index + 1 : -1]
    return '.'.join(module_parts) or None


def _has_private_segment(module: str) -> bool:
    return any(part.startswith('_') and not part.startswith('__') for part in module.split('.'))


def _requested_source_paths(
    root: Path,
    requested_paths: Optional[Sequence[Path]],
) -> Optional[Set[str]]:
    if not requested_paths:
        return None
    rels = {
        relative_posix_path_or_empty(root, path) for path in _iter_scan_paths(root, requested_paths)
    }
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        rel = relative_posix_path_or_empty(root, candidate)
        if (
            rel
            and rel not in EXCLUDE_PATHS
            and (
                _is_extensionless_scan_target(rel, candidate)
                or _is_package_entrypoint_scan_target(rel, candidate)
                or (_matches_scan_root(rel) and candidate.suffix in SCAN_SUFFIXES)
            )
        ):
            rels.add(rel)
    return {rel for rel in rels if rel}


def _may_need_private_access_scan(text: str) -> bool:
    return any(hint in text for hint in _PRIVATE_ACCESS_IMPORT_HINTS)


def _should_parse_source(
    *,
    text: str,
    is_extensionless_entrypoint: bool,
    is_package_entrypoint: bool,
) -> bool:
    if is_extensionless_entrypoint or is_package_entrypoint:
        return True
    return _may_need_private_access_scan(text)


def _resolve_relative_import_module(
    source_module: str,
    *,
    level: int,
    module: Optional[str],
) -> Optional[str]:
    parts = source_module.split('.')
    parent_size = len(parts) - (level - 1)
    if parent_size <= 0:
        return None
    resolved_parts = parts[:parent_size]
    if module:
        resolved_parts.extend(module.split('.'))
    return '.'.join(resolved_parts)


def _iter_import_modules(
    tree: ast.AST,
    *,
    source_module: Optional[str],
) -> Iterator[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level:
            if source_module is None:
                continue
            base_module = _resolve_relative_import_module(
                source_module,
                level=node.level,
                module=node.module,
            )
        else:
            base_module = node.module
        if not base_module:
            continue
        yield base_module
        for alias in node.names:
            if not alias.name.startswith('_'):
                continue
            yield f'{base_module}.{alias.name}'


def _is_forbidden_private_access(
    module: str,
    *,
    source_module: str,
    is_extensionless_entrypoint: bool,
) -> bool:
    if is_extensionless_entrypoint:
        return module.startswith('_') and module != _GITHOOK_BOOTSTRAP_MODULE
    source_root = source_module.split('.', 1)[0]
    return (
        module.startswith(source_root + '.')
        and _has_private_segment(module)
        and not module.startswith(source_module + '.')
    )


def _collect_pairs(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
) -> Tuple[Set[str], List[str]]:
    pairs: Set[str] = set()
    issues: List[str] = []
    for path in _iter_scan_paths(root, requested_paths):
        rel = relative_posix_path_or_empty(root, path)
        is_extensionless_entrypoint = rel in EXTENSIONLESS_PATHS
        is_package_entrypoint = is_execution_surface_private_access_package_entrypoint_path(rel)
        source_module = _source_module_for_relpath(rel)
        if not source_module and not is_extensionless_entrypoint:
            continue
        text = read_text(path, encoding='utf-8')
        if not _should_parse_source(
            text=text,
            is_extensionless_entrypoint=is_extensionless_entrypoint,
            is_package_entrypoint=is_package_entrypoint,
        ):
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            issues.append(
                'parse_error:{}:{}:{}'.format(
                    rel,
                    int(exc.lineno or 1),
                    str(exc.msg or 'syntax error'),
                )
            )
            continue
        source_module_text = source_module or ''
        for module in _iter_import_modules(tree, source_module=source_module):
            if not _is_forbidden_private_access(
                module,
                source_module=source_module_text,
                is_extensionless_entrypoint=is_extensionless_entrypoint,
            ):
                continue
            pairs.add(f'{rel}|{module}')
    return pairs, issues
