"""Compat-import policy check logic.

Responsibility: Implement core scan and fingerprinting logic for compat-imports.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: Repo scanning, AST analysis, and fingerprinting; no direct CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.compat_import_policy_state as policy_state
from di_effect_tooling.repo.compat_import_cache_state import compute_repo_state
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.policy.fingerprint import compute_cache_key as fingerprint_cache_key
from di_effect_tooling.repo.policy.fingerprint import (
    compute_path_fingerprint as fingerprint_path_fingerprint,
)

# ============================================================================
# Cache Helpers
# ============================================================================


def resolve_scan_targets(root: Path, requested_paths: Optional[Sequence[Path]]) -> List[Path]:
    """Resolve file or directory targets for compat-import scanning.

    Args:
        root (Path): Repository root.
        requested_paths (Optional[Sequence[Path]]): Explicit scan targets.

    Returns:
        List[Path]: Resolved absolute scan target paths.
    """
    if not requested_paths:
        targets: List[Path] = list(package_src_paths(root))
        for extra in policy_state.EXTRA_PATHS:
            extra_path = root / extra
            if extra_path.exists():
                targets.append(extra_path)
        return targets
    targets = []
    seen = set()
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        resolved = candidate.resolve()
        if not resolved.exists() or resolved in seen:
            continue
        seen.add(resolved)
        targets.append(resolved)
    return targets


def _iter_cache_input_paths(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Optional[Path] = None,
) -> List[Path]:
    """Return file paths that contribute to the compat-import cache fingerprint.

    Args:
        root (Path): Repository root.
        targets (Sequence[Path]): Resolved scan targets.
        package_targets (Sequence[Tuple[Path, Path]]): Scanned package source and root paths.
        script_path (Optional[Path]): Explicit script path to include in fingerprint.

    Returns:
        List[Path]: Sorted absolute paths of all cache contributors.
    """
    inputs: List[Path] = []
    seen = set()

    def _add(path: Path) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for target in targets:
        if target.is_file():
            if target.suffix == '.py':
                _add(target)
            continue
        # Note: Broad scanning for file-level fingerprinting should match policy execution.
        # This implementation matches the one in scripts/checks/check_compat_imports.py.
        # Since we use compute_path_fingerprint, we only need to identify top-level dirs/files here.
        _add(target)

    for rel_path in policy_state.COMPAT_IMPORT_CACHE_INPUT_PATHS:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)

    if script_path is not None:
        _add(script_path)

    return sorted(inputs)


def compute_fingerprint(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Optional[Path] = None,
) -> Optional[str]:
    """Compute a stable fingerprint for a compat-import scan run.

    Args:
        root (Path): Repository root.
        targets (Sequence[Path]): Resolved scan targets.
        package_targets (Sequence[Tuple[Path, Path]]): Scanned package source and root paths.
        script_path (Optional[Path]): Explicit script path to include in fingerprint.

    Returns:
        Optional[str]: SHA256 hex digest of contributor tokens.
    """
    input_paths = _iter_cache_input_paths(
        root,
        targets,
        package_targets,
        script_path=script_path,
    )
    return fingerprint_path_fingerprint(input_paths)


def compute_compat_repo_state(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Path,
    env: Optional[Dict[str, str]] = None,
) -> Optional[dict]:
    """Compute repository-wide metadata state for cache-hit validation.

    Args:
        root (Path): Repository root.
        targets (Sequence[Path]): Scanned paths.
        package_targets (Sequence[Tuple[Path, Path]]): Scanned package source and root paths.
        script_path (Path): Path to the check script.
        env (Optional[Dict[str, str]]): Execution environment.

    Returns:
        Optional[dict]: Cheap repo-state summary dictionary.
    """
    return compute_repo_state(
        root=root,
        targets=targets,
        package_targets=package_targets,
        cache_input_paths=policy_state.COMPAT_IMPORT_CACHE_INPUT_PATHS,
        script_path=script_path,
        env=env,
    )


def cache_key(targets: Sequence[Path]) -> str:
    """Return a stable cache key for a compat-import scan run.

    Args:
        targets (Sequence[Path]): Scanned paths.

    Returns:
        str: Stable cache key digest.
    """
    return fingerprint_cache_key(targets)
