"""Package-import contract logic.

Responsibility: Implement core scan and fingerprinting logic for package-import contracts.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: Repo scanning, AST analysis, and fingerprinting; no direct CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

import di_effect_tooling.repo.package_import_policy_state as policy_state
from di_effect_tooling.repo.policy.fingerprint import compute_cache_key as fingerprint_cache_key
from di_effect_tooling.repo.policy.fingerprint import (
    compute_path_fingerprint as fingerprint_path_fingerprint,
)

# ============================================================================
# Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails.

    Args:
        path (Path): Path to resolve.

    Returns:
        Path: Resolved absolute path.
    """
    try:
        return path.resolve()
    except OSError:
        return path


def cache_key(package_dirs: Sequence[Path]) -> str:
    """Return a stable cache key for a package-directory set.

    Args:
        package_dirs (Sequence[Path]): Scanned package directories.

    Returns:
        str: SHA256 hex digest.
    """
    return fingerprint_cache_key(package_dirs)


def compute_fingerprint(
    root: Path,
    package_dirs: Sequence[Path],
    input_paths: Sequence[Path] = (),
    script_path: Optional[Path] = None,
) -> Optional[str]:
    """Compute a stable fingerprint for a package-import scan run.

    Args:
        root (Path): Repository root.
        package_dirs (Sequence[Path]): Scanned package directories.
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

    for path in package_dirs:
        _add(path)
    for rel_path in input_paths:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)
    if script_path is not None:
        _add(script_path)

    return fingerprint_path_fingerprint(inputs)
