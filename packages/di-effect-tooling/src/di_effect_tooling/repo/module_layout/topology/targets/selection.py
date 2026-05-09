"""Module-layout target-selection helpers.

Responsibility: resolve governed file sets plus stable path-selection helpers for
topology consumers.
Usage: import from module-layout CLI, normalization control helpers, and
semantic-subpackage topology helpers.
Boundary: filesystem traversal and governed path selection only; policy matching
and context resolution stay in sibling modules.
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
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.path_scan import iter_paths_by_suffix
from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.repo.module_layout.topology.targets.context import is_module_layout_target
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_context,
)
from di_effect_tooling.repo.module_layout.topology.targets.policy import _spec_paths
from di_effect_tooling.repo.module_layout.topology.targets.policy import _target_specs

# ============================================================================
# Public API
# ============================================================================


def iter_module_layout_target_files(root: Path, policy: dict) -> List[Path]:
    """Return all governed module-layout target files in stable order."""
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for path in _iter_python_target_candidates(root):
        _append_target_path(resolved, seen, root=root, path=path, policy=policy)
    for path in _iter_non_python_target_candidates(root, policy):
        _append_target_path(resolved, seen, root=root, path=path, policy=policy)
    return stable_paths(resolved)


def resolve_module_layout_changed_files(
    root: Path,
    changed_paths: Sequence[str],
    policy: dict,
) -> List[Path]:
    """Return changed files covered by module-layout policy."""
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for rel in changed_paths:
        path = (root / rel).resolve()
        _append_target_path(resolved, seen, root=root, path=path, policy=policy)
    return stable_paths(resolved)


def resolve_module_layout_explicit_target_files(
    root: Path,
    paths: Sequence[Path],
    policy: dict,
) -> Optional[List[Path]]:
    """Resolve explicit file or directory inputs into governed target files."""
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
    return stable_paths(resolved)


# ============================================================================
# Private Helpers
# ============================================================================


def _append_target_path(
    resolved: List[Path],
    seen: Set[Path],
    *,
    root: Path,
    path: Path,
    policy: dict,
) -> None:
    if not path.exists() or not path.is_file():
        return
    real = path.resolve()
    if real in seen or not is_module_layout_target(root, real, policy):
        return
    seen.add(real)
    resolved.append(real)


def _path_tokens(paths: Sequence[Path]) -> Tuple[str, ...]:
    return tuple(path.as_posix() for path in stable_paths(paths))


def _governed_directory_python_files(
    root: Path,
    directory: Path,
    policy: dict,
    *,
    contexts: Tuple[str, ...],
    public_only: bool = False,
) -> List[Path]:
    resolved: List[Path] = []
    for path in directory.glob('*.py'):
        candidate = path.resolve()
        if candidate.name == '__init__.py':
            continue
        if public_only and candidate.stem.startswith('_'):
            continue
        if resolve_module_layout_context(root, candidate, policy) in contexts:
            resolved.append(candidate)
    return stable_paths(resolved)


def _iter_python_target_candidates(root: Path) -> Iterable[Path]:
    return iter_paths_by_suffix(
        root,
        suffixes=['.py'],
        skip_roots=set(DEFAULT_SKIP_ROOTS),
        skip_parts=_module_layout_scan_skip_parts(),
    )


def _module_layout_scan_skip_parts() -> Set[str]:
    skip_parts = set(DEFAULT_SKIP_PARTS)
    skip_parts.discard('var')
    return skip_parts


def _iter_non_python_target_candidates(root: Path, policy: dict) -> Iterable[Path]:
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
