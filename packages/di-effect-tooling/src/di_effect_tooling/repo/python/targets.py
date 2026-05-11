"""Shared Python target and batching helpers.

Responsibility: normalize explicit and changed-file Python targets plus stable package batching.
Usage: import from repo policy, Python CLI runtimes, and focused scripts that need shared target logic.
Boundary: path resolution and string grouping only; command execution and cache policy stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from pathlib import PurePosixPath
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Union

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import normalize_path
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.layout.githooks import is_extensionless_githook_entrypoint_path

# ============================================================================
# Types and Constants
# ============================================================================

PYTHON_SOURCE_SUFFIXES = ('.py', '.pyi')
PYTHON_CACHEABLE_TARGET_SUFFIXES = (*PYTHON_SOURCE_SUFFIXES, '')
_PACKAGE_KEY_MIN_PARTS = 2
_PACKAGE_ROOT = 'packages'

# ============================================================================
# Public API
# ============================================================================


def resolve_python_targets(
    root: Path,
    paths: Iterable[Union[str, Path]],
    *,
    expand_directories: bool = False,
) -> List[str]:
    """Return normalized Python targets from one explicit path iterable."""
    targets: List[str] = []
    seen = set()
    suffixes = list(PYTHON_SOURCE_SUFFIXES)
    for raw_path in paths:
        resolved = normalize_path(Path(raw_path), root)
        if resolved.is_dir():
            candidates = (
                iter_repo_paths_by_suffix(resolved, suffixes=suffixes)
                if expand_directories
                else [resolved]
            )
        elif _is_python_target(_format_target(root, resolved)):
            if not resolved.is_file():
                continue
            candidates = [resolved]
        else:
            continue
        for candidate in candidates:
            target = _format_target(root, candidate)
            if target in seen:
                continue
            seen.add(target)
            targets.append(target)
    return targets


def collect_changed_python_targets(
    root: Path,
    changed_files: Sequence[str],
    *,
    roots: Sequence[str],
) -> List[str]:
    """Return changed Python file targets that live under one set of roots."""
    normalized_roots = tuple(str(item).rstrip('/') for item in roots if str(item or '').strip())
    scoped: List[str] = []
    seen = set()
    for item in changed_files:
        normalized = Path(str(item or '')).as_posix()
        if not _target_under_roots(normalized, normalized_roots):
            continue
        if not _is_collectable_python_target(root, normalized):
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        scoped.append(normalized)
    return scoped


def resolve_changed_python_targets(
    root: Path,
    *,
    roots: Sequence[str],
    fallback: Sequence[str] = (),
) -> List[str]:
    """Return changed Python targets from the working tree or one fallback scope."""
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return list(fallback)
    targets = collect_changed_python_targets(root, changed, roots=roots)
    return targets or list(fallback)


def batch_python_targets_by_package(targets: Sequence[str]) -> List[List[str]]:
    """Return stable target batches grouped by `packages/<name>` when possible."""
    package_buckets = {}
    misc_targets: List[str] = []
    seen = set()
    for raw in targets:
        target = str(raw or '').strip().replace('\\', '/')
        if not target or target in seen:
            continue
        seen.add(target)
        package_key = _package_key(target)
        if package_key is None:
            misc_targets.append(target)
            continue
        package_buckets.setdefault(package_key, []).append(target)
    buckets = [sorted(package_buckets[key]) for key in sorted(package_buckets)]
    if misc_targets:
        buckets.append(sorted(misc_targets))
    return [batch for batch in buckets if batch]


# ============================================================================
# Private Helpers
# ============================================================================


def _format_target(root: Path, candidate: Path) -> str:
    try:
        return candidate.relative_to(root).as_posix()
    except ValueError:
        return str(candidate)


def _is_python_target(target: str) -> bool:
    path = PurePosixPath(target)
    return (
        path.suffix.lower() in PYTHON_SOURCE_SUFFIXES
        or is_extensionless_githook_entrypoint_path(target)
    )


def _target_under_roots(target: str, roots: Sequence[str]) -> bool:
    return any(target == root or target.startswith(root + '/') for root in roots)


def _is_collectable_python_target(root: Path, target: str) -> bool:
    if not _is_python_target(target):
        return False
    full_path = (root / Path(target)).resolve()
    return full_path.is_file()


def _package_key(target: str) -> Optional[str]:
    parts = PurePosixPath(target).parts
    if len(parts) < _PACKAGE_KEY_MIN_PARTS or parts[0] != _PACKAGE_ROOT:
        return None
    return '/'.join(parts[:_PACKAGE_KEY_MIN_PARTS])
