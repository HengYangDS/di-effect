"""Module-layout target resolution helpers.

Responsibility: resolve governed files, contexts, and path-specific exceptions for module layout.
Usage: import from checks and normalizers that need path classification or governed target sets.
Boundary: pure helpers over an already-loaded policy payload plus filesystem path inputs only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from pathlib import PurePosixPath
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import open_text
from di_effect_tooling.repo._module_layout_policy_common import _string_tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_module_layout_target',
    'iter_module_layout_target_files',
    'path_allowed_top_level_calls',
    'resolve_module_layout_changed_files',
    'resolve_module_layout_context',
    'resolve_module_layout_explicit_target_files',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_module_layout_context(root: Path, path: Path, policy: dict) -> str:
    """Return the canonical module-layout context for one path.

    Args:
        root (Path): Repository root.
        path (Path): Candidate file path.
        policy (dict): Loaded module-layout policy payload.

    Returns:
        str: Canonical context name, or `other`.
    """
    rel = _relative_posix(root, path)
    if rel is None:
        return 'other'
    for spec in _target_specs(policy):
        if _target_spec_matches(rel, path, spec):
            return str(spec.get('context', 'other') or 'other')
    return 'other'


def is_module_layout_target(root: Path, path: Path, policy: dict) -> bool:
    """Return whether one path is governed by module-layout policy.

    Args:
        root (Path): Repository root.
        path (Path): Candidate file path.
        policy (dict): Loaded module-layout policy payload.

    Returns:
        bool: `True` when the path is a governed module-layout target.
    """
    return resolve_module_layout_context(root, path, policy) != 'other'


def iter_module_layout_target_files(root: Path, policy: dict) -> List[Path]:
    """Return all governed module-layout target files in stable order.

    Args:
        root (Path): Repository root.
        policy (dict): Loaded module-layout policy payload.

    Returns:
        List[Path]: Stable governed target file list.
    """
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for path in iter_repo_paths_by_suffix(root, suffixes=['.py']):
        _append_target_path(resolved, seen, root=root, path=path, policy=policy)
    for path in _iter_non_python_target_candidates(root, policy):
        _append_target_path(resolved, seen, root=root, path=path, policy=policy)
    return _sorted_paths(resolved)


def resolve_module_layout_changed_files(
    root: Path,
    changed_paths: Sequence[str],
    policy: dict,
) -> List[Path]:
    """Return changed files covered by module-layout policy.

    Args:
        root (Path): Repository root.
        changed_paths (Sequence[str]): Repo-relative changed paths.
        policy (dict): Loaded module-layout policy payload.

    Returns:
        List[Path]: Stable governed changed-file list.
    """
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for rel in changed_paths:
        path = (root / rel).resolve()
        _append_target_path(resolved, seen, root=root, path=path, policy=policy)
    return _sorted_paths(resolved)


def resolve_module_layout_explicit_target_files(
    root: Path,
    paths: Sequence[Path],
    policy: dict,
) -> Optional[List[Path]]:
    """Resolve explicit file or directory inputs into governed target files.

    Args:
        root (Path): Repository root.
        paths (Sequence[Path]): Explicit file or directory inputs.
        policy (dict): Loaded module-layout policy payload.

    Returns:
        Optional[List[Path]]: Stable governed file list, or `None` when no explicit inputs exist.
    """
    if not paths:
        return None
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        candidate = candidate.resolve()
        if candidate.is_file():
            _append_target_path(resolved, seen, root=root, path=candidate, policy=policy)
            continue
        if not candidate.is_dir():
            continue
        for nested in _iter_explicit_directory_files(candidate):
            _append_target_path(resolved, seen, root=root, path=nested, policy=policy)
    return _sorted_paths(resolved)


def path_allowed_top_level_calls(root: Path, path: Path, policy: dict) -> Tuple[str, ...]:
    """Return path-specific top-level call exceptions.

    Args:
        root (Path): Repository root.
        path (Path): Candidate file path.
        policy (dict): Loaded module-layout policy payload.

    Returns:
        Tuple[str, ...]: Allowed top-level call names for the path.
    """
    rel = _relative_posix(root, path)
    if rel is None:
        return ()
    calls: List[str] = []
    for item in _path_exception_specs(policy):
        if not _matches_any_pattern(rel, _spec_paths(item)):
            continue
        for call_name in _string_tuple(item.get('calls')):
            if call_name not in calls:
                calls.append(call_name)
    return tuple(calls)


# ============================================================================
# Private Helpers
# ============================================================================


def _target_specs(policy: dict) -> Tuple[dict, ...]:
    """Return normalized target specifications.

    Args:
        policy (dict): Loaded module-layout policy payload.

    Returns:
        Tuple[dict, ...]: Normalized target specification tuple.
    """
    raw = policy.get('targets')
    if not isinstance(raw, list):
        return ()
    specs = []
    for item in raw:
        if isinstance(item, dict):
            specs.append(item)
    return tuple(specs)


def _path_exception_specs(policy: dict) -> Tuple[dict, ...]:
    """Return normalized path-specific exception specifications.

    Args:
        policy (dict): Loaded module-layout policy payload.

    Returns:
        Tuple[dict, ...]: Normalized path-exception specification tuple.
    """
    raw = policy.get('top_level_call_exceptions')
    if not isinstance(raw, list):
        return ()
    specs = []
    for item in raw:
        if isinstance(item, dict):
            specs.append(item)
    return tuple(specs)


def _spec_paths(spec: dict) -> Tuple[str, ...]:
    """Return normalized path patterns for one spec.

    Args:
        spec (dict): One target or exception specification.

    Returns:
        Tuple[str, ...]: Normalized repo-relative path patterns.
    """
    return _string_tuple(spec.get('paths'))


def _relative_posix(root: Path, path: Path) -> Optional[str]:
    """Return one repository-relative POSIX path string.

    Args:
        root (Path): Repository root.
        path (Path): Candidate filesystem path.

    Returns:
        Optional[str]: Repo-relative POSIX path string, or `None`.
    """
    try:
        rel = path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return rel.as_posix()


def _target_spec_matches(rel: str, path: Path, spec: dict) -> bool:
    """Return whether one path matches a target specification.

    Args:
        rel (str): Repo-relative POSIX path string.
        path (Path): Candidate filesystem path.
        spec (dict): One target specification.

    Returns:
        bool: `True` when the path matches the specification.
    """
    patterns = _spec_paths(spec)
    if not patterns:
        return False
    if not _matches_any_pattern(rel, patterns):
        return False
    if not path.exists() or not path.is_file():
        return False
    return not (spec.get('require_python_shebang', False) and not _has_python_shebang(path))


def _matches_any_pattern(rel: str, patterns: Sequence[str]) -> bool:
    """Return whether one relative path matches any policy glob.

    Args:
        rel (str): Repo-relative POSIX path string.
        patterns (Sequence[str]): Policy glob patterns.

    Returns:
        bool: `True` when any pattern matches the path.
    """
    return any(re.match(_glob_pattern_to_regex(pattern), rel) for pattern in patterns)


def _has_python_shebang(path: Path) -> bool:
    """Return whether one file starts with a Python shebang.

    Args:
        path (Path): Candidate file path.

    Returns:
        bool: `True` when the file starts with a Python shebang.
    """
    try:
        with open_text(path, encoding='utf-8', errors='ignore') as handle:
            first_line = handle.readline().strip().lower()
    except OSError:
        return False
    return first_line.startswith('#!') and 'python' in first_line


def _append_target_path(
    resolved: List[Path],
    seen: Set[Path],
    *,
    root: Path,
    path: Path,
    policy: dict,
) -> None:
    """Append one target path when governed and unseen.

    Args:
        resolved (List[Path]): Accumulated resolved target paths.
        seen (Set[Path]): Seen real paths.
        root (Path): Repository root.
        path (Path): Candidate filesystem path.
        policy (dict): Loaded module-layout policy payload.
    """
    if not path.exists() or not path.is_file():
        return
    real = path.resolve()
    if real in seen or not is_module_layout_target(root, real, policy):
        return
    seen.add(real)
    resolved.append(real)


def _sorted_paths(paths: Sequence[Path]) -> List[Path]:
    """Return paths sorted by repository-stable POSIX spelling.

    Args:
        paths (Sequence[Path]): Candidate path sequence.

    Returns:
        List[Path]: Sorted path list.
    """
    return sorted(paths, key=lambda path: path.as_posix())


def _iter_non_python_target_candidates(root: Path, policy: dict) -> Iterable[Path]:
    """Yield policy target candidates that are not covered by `.py` suffix scans.

    Args:
        root (Path): Repository root.
        policy (dict): Loaded module-layout policy payload.

    Yields:
        Path: One governed non-Python target candidate.
    """
    seen: Set[Path] = set()
    for spec in _target_specs(policy):
        for pattern in _spec_paths(spec):
            if PurePosixPath(pattern).suffix == '.py':
                continue
            for candidate in sorted(root.glob(pattern)):
                if not candidate.is_file():
                    continue
                real = candidate.resolve()
                if real in seen:
                    continue
                seen.add(real)
                yield real


def _iter_explicit_directory_files(directory: Path) -> Iterable[Path]:
    """Yield candidate files for one explicit directory argument.

    Args:
        directory (Path): Explicit directory input.

    Yields:
        Path: One nested candidate file path.
    """
    seen: Set[Path] = set()
    for path in directory.rglob('*.py'):
        real = path.resolve()
        if real in seen:
            continue
        seen.add(real)
        yield real
    for path in directory.rglob('*'):
        if not path.is_file() or path.suffix == '.py':
            continue
        real = path.resolve()
        if real in seen:
            continue
        seen.add(real)
        yield real


def _glob_pattern_to_regex(pattern: str) -> str:
    """Return one anchored regex for a repo-relative glob pattern.

    Args:
        pattern (str): Repo-relative glob pattern.

    Returns:
        str: Anchored regex string matching the glob.
    """
    globstar_dir = '__DI_EFFECT_GLOBSTAR_DIR__'
    globstar_any = '__DI_EFFECT_GLOBSTAR_ANY__'
    escaped = re.escape(pattern)
    escaped = escaped.replace(r'\*\*/', globstar_dir)
    escaped = escaped.replace(r'\*\*\/', globstar_dir)
    escaped = escaped.replace(r'\*\*', globstar_any)
    escaped = escaped.replace(r'\*', r'[^/]*')
    escaped = escaped.replace(r'\?', r'[^/]')
    escaped = escaped.replace(globstar_dir, r'(?:[^/]+/)*')
    escaped = escaped.replace(globstar_any, r'.*')
    return r'^{0}$'.format(escaped)
