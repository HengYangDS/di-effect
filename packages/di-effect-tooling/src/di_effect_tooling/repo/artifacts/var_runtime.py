"""Disposable var-runtime artifact helpers.

Responsibility: identify disposable ``var/`` runtime products that may be removed after checks.
Usage: share target selection between cleanup commands and no-residue gates.
Boundary: filesystem target discovery only; live var/system, var/tools, var/venvs, and registered
artifact buckets remain owned by their concrete runtime surfaces.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

VAR_DISPOSABLE_PATHS = (
    Path('var/cache'),
    Path('var/reports'),
)
VAR_TEMP_PATH = Path('var/tmp')
PYTEST_TEMP_PATH = VAR_TEMP_PATH / 'pytest'
PYTEST_RUN_PREFIX = 'run-'
PYTEST_RUN_PID_PARTS = 2
PYTEST_RUN_STALE_SECONDS = 12 * 60 * 60
VAR_EMPTY_DIR_PATHS = (
    Path('var/benchmarks'),
    Path('var/data'),
    Path('var/evidence'),
)

# ============================================================================
# Public API
# ============================================================================


def collect_disposable_var_paths(
    root: Path,
    *,
    preserve_paths: Iterable[Path] = (),
) -> List[Path]:
    """Return disposable ``var/`` paths for cleanup."""
    protected = _protected_paths(root, preserve_paths)
    paths = []
    paths.extend(_disposable_roots(root, VAR_DISPOSABLE_PATHS, protected=protected))
    paths.extend(_disposable_var_tmp_paths(root, protected=protected))
    paths.extend(_existing_empty_dirs(root, VAR_EMPTY_DIR_PATHS))
    return sorted(paths, key=lambda item: item.relative_to(root.resolve()).as_posix())


# ============================================================================
# Private Helpers
# ============================================================================


def _existing_paths(root: Path, paths: Iterable[Path]) -> List[Path]:
    existing = []
    for relative in paths:
        path = root / relative
        if path.exists() and _is_under_root(root, path):
            existing.append(path)
    return existing


def _disposable_roots(
    root: Path,
    paths: Iterable[Path],
    *,
    protected: Iterable[Path],
) -> List[Path]:
    protected_items = tuple(protected)
    targets: List[Path] = []
    for disposable_root in _existing_paths(root, paths):
        targets.extend(_collect_disposable_tree(disposable_root, protected=protected_items))
    return targets


def _collect_disposable_tree(path: Path, *, protected: Iterable[Path]) -> List[Path]:
    if _is_protected_or_descendant(path, protected):
        return []
    if not _is_protected_ancestor(path, protected):
        return [path]
    if not path.is_dir():
        return []
    targets: List[Path] = []
    try:
        children = sorted(path.iterdir())
    except OSError:
        return []
    for child in children:
        targets.extend(_collect_disposable_tree(child, protected=protected))
    return targets


def _existing_empty_dirs(root: Path, paths: Iterable[Path]) -> List[Path]:
    return [path for path in _existing_paths(root, paths) if _is_empty_dir(path)]


def _disposable_var_tmp_paths(root: Path, *, protected: Iterable[Path]) -> List[Path]:
    var_tmp = root / VAR_TEMP_PATH
    if not var_tmp.exists() or not _is_under_root(root, var_tmp):
        return []
    if _is_protected_or_descendant(var_tmp, protected):
        return []
    if _is_protected_ancestor(var_tmp, protected):
        if not var_tmp.is_dir():
            return []
        targets: List[Path] = []
        for entry in sorted(var_tmp.iterdir()):
            if entry.name == PYTEST_TEMP_PATH.name and _has_protected_pytest_tmp_root(root):
                continue
            targets.extend(_collect_disposable_tree(entry, protected=protected))
        return targets
    if not var_tmp.is_dir():
        return [var_tmp]
    if not _has_protected_pytest_tmp_root(root):
        return [var_tmp]
    return [
        entry
        for entry in sorted(var_tmp.iterdir())
        if entry.name != PYTEST_TEMP_PATH.name and _is_under_root(root, entry)
    ]


def _has_protected_pytest_tmp_root(root: Path) -> bool:
    pytest_tmp = root / PYTEST_TEMP_PATH
    if not pytest_tmp.is_dir() or not _is_under_root(root, pytest_tmp):
        return False
    try:
        candidates = list(pytest_tmp.iterdir())
    except OSError:
        return True
    return any(_is_protected_pytest_run_dir(candidate) for candidate in candidates)


def _is_protected_pytest_run_dir(candidate: Path) -> bool:
    if not candidate.is_dir() or not candidate.name.startswith(PYTEST_RUN_PREFIX):
        return False
    pid = _pid_from_pytest_run_name(candidate.name)
    if pid is not None and _process_exists(pid):
        return True
    return not _is_stale(candidate, stale_after_seconds=PYTEST_RUN_STALE_SECONDS)


def _pid_from_pytest_run_name(name: str) -> Optional[int]:
    parts = name.split('-', 2)
    if len(parts) < PYTEST_RUN_PID_PARTS:
        return None
    try:
        pid = int(parts[1])
    except ValueError:
        return None
    if pid <= 0:
        return None
    return pid


def _process_exists(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _is_stale(path: Path, *, stale_after_seconds: int) -> bool:
    try:
        return path.stat().st_mtime <= time.time() - stale_after_seconds
    except OSError:
        return False


def _is_under_root(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _is_empty_dir(path: Path) -> bool:
    return path.is_dir() and not any(path.iterdir())


def _protected_paths(root: Path, paths: Iterable[Path]) -> Tuple[Path, ...]:
    protected = []
    resolved_root = root.resolve()
    for raw in paths:
        candidate = raw if raw.is_absolute() else root / raw
        try:
            resolved = candidate.resolve()
            resolved.relative_to(resolved_root)
        except (OSError, ValueError):
            continue
        protected.append(resolved)
    return tuple(protected)


def _is_protected_or_descendant(path: Path, protected: Iterable[Path]) -> bool:
    resolved = path.resolve()
    for protected_path in protected:
        try:
            resolved.relative_to(protected_path)
        except ValueError:
            continue
        return True
    return False


def _is_protected_ancestor(path: Path, protected: Iterable[Path]) -> bool:
    resolved = path.resolve()
    for protected_path in protected:
        try:
            protected_path.relative_to(resolved)
        except ValueError:
            continue
        return protected_path != resolved
    return False
