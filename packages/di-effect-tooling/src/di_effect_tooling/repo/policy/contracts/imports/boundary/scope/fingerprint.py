"""Import-boundary cache fingerprinting."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_cache_key as fingerprint_cache_key,
)
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_path_fingerprint as fingerprint_path_fingerprint,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.paths.normalization import (
    safe_resolve,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.policy.settings import (
    IMPORT_BOUNDARY_CACHE_INPUT_PATHS,
)

# ============================================================================
# Public API
# ============================================================================


def cache_key(boundary_files: Sequence[Path]) -> str:
    """Return a stable cache key for one import-boundary scan scope."""
    return fingerprint_cache_key(boundary_files)


def compute_fingerprint(
    root: Path,
    boundary_files: Sequence[Path],
    input_paths: Optional[Sequence[Path]] = None,
    script_path: Optional[Path] = None,
) -> Optional[str]:
    """Compute a stable fingerprint for one import-boundary scan scope."""
    contributor_paths = iter_cache_input_paths(
        root,
        boundary_files,
        IMPORT_BOUNDARY_CACHE_INPUT_PATHS if input_paths is None else input_paths,
        script_path=script_path,
    )
    return fingerprint_path_fingerprint(contributor_paths)


def iter_cache_input_paths(
    root: Path,
    boundary_files: Sequence[Path],
    input_paths: Sequence[Path],
    script_path: Optional[Path] = None,
) -> List[Path]:
    """Return cache inputs for one import-boundary scan."""
    inputs: List[Path] = []
    seen = set()

    def _add(path: Path) -> None:
        resolved = safe_resolve(path)
        if not resolved.exists() or resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in boundary_files:
        _add(path)
    for rel_path in input_paths:
        _add(root / rel_path)
    if script_path is not None:
        _add(script_path)
    return sorted(inputs)
