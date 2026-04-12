"""Module-dependency contract logic.

Responsibility: Implement core scan and fingerprinting logic for module-dependency contracts.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: Repo scanning, AST analysis, and fingerprinting; no direct CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

import di_effect_tooling.repo.module_dependency_policy_state as policy_state
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.repo.module_dependency_contracts_policy import (
    MODULE_DEPENDENCY_SCOPE_ROWS,
    ModuleDependencyContract,
)
from di_effect_tooling.repo.module_scope_analysis import best_module_scope_for_relpath
from di_effect_tooling.repo.module_scope_analysis import iter_scope_python_files
from di_effect_tooling.repo.policy.fingerprint import compute_cache_key as fingerprint_cache_key
from di_effect_tooling.repo.policy.fingerprint import (
    compute_path_fingerprint as fingerprint_path_fingerprint,
)

# ============================================================================
# Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw path on failure.

    Args:
        path (Path): Path to resolve.

    Returns:
        Path: Resolved absolute path.
    """
    try:
        return path.resolve()
    except OSError:
        return path


def _normalize_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path string.

    Args:
        root (Path): Repository root.
        path (Path): Path to normalize.

    Returns:
        str: Repo-relative posix path.
    """
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ''
    return rel.as_posix()


def _scope_for_relpath(rel_path: str) -> Optional[ModuleDependencyContract]:
    """Return the best matching governed module scope for one repo-relative path.

    Args:
        rel_path (str): Repo-relative path.

    Returns:
        Optional[ModuleDependencyContract]: Best matching scope record.
    """
    return best_module_scope_for_relpath(rel_path, MODULE_DEPENDENCY_SCOPE_ROWS)


def iter_governed_python_files(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
) -> List[Path]:
    """Return governed Python files, optionally scoped to requested targets.

    Args:
        root (Path): Repository root.
        requested_paths (Optional[Sequence[Path]]): Optional scoped targets.

    Returns:
        List[Path]: Governed Python file paths.
    """
    if not requested_paths:
        files = iter_scope_python_files(root, MODULE_DEPENDENCY_SCOPE_ROWS)
        return sorted(files, key=lambda path: path.as_posix())
    found = {}
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        if not candidate.exists():
            continue
        if candidate.is_file():
            rel = _normalize_rel(root, candidate)
            if candidate.suffix != '.py' or not rel or _scope_for_relpath(rel) is None:
                continue
            found.setdefault(rel, candidate)
            continue
        for path in iter_repo_paths_by_suffix(root, paths=[candidate], suffixes=['.py']):
            rel = _normalize_rel(root, path)
            if not rel or _scope_for_relpath(rel) is None:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def cache_key(paths: Sequence[Path]) -> str:
    """Return a stable cache key for a module-dependency scan run.

    Args:
        paths (Sequence[Path]): Paths to include in the key.

    Returns:
        str: SHA256 hex digest.
    """
    return fingerprint_cache_key(paths)


def compute_fingerprint(
    root: Path,
    governed_files: Sequence[Path],
    input_paths: Sequence[Path] = (),
    script_path: Optional[Path] = None,
) -> Optional[str]:
    """Compute a stable fingerprint for a module-dependency scan run.

    Args:
        root (Path): Repository root.
        governed_files (Sequence[Path]): Scanned files.
        input_paths (Sequence[Path]): Additional input files to include.
        script_path (Optional[Path]): Explicit script path to include.

    Returns:
        Optional[str]: SHA256 hex digest of contributor tokens.
    """
    inputs: List[Path] = []
    seen: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = _safe_resolve(path)
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in governed_files:
        _add(path)
    for rel_path in input_paths:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)
    if script_path is not None:
        _add(script_path)

    return fingerprint_path_fingerprint(inputs)
