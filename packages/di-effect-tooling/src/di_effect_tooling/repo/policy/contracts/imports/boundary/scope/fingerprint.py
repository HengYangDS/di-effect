"""Import-boundary cache fingerprinting."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_cache_key as fingerprint_cache_key,
)
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_repo_path_content_fingerprint,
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


def cache_key(boundary_files: Sequence[Path], *, root: Path | None = None) -> str:
    """Return a stable cache key for one import-boundary scan scope."""
    return fingerprint_cache_key(boundary_files, root=root)


def compute_fingerprint(
    root: Path,
    boundary_files: Sequence[Path],
    input_paths: Sequence[Path] | None = None,
    script_path: Path | None = None,
) -> str | None:
    """Compute a stable fingerprint for one import-boundary scan scope."""
    contributor_paths = iter_cache_input_paths(
        root,
        boundary_files,
        IMPORT_BOUNDARY_CACHE_INPUT_PATHS if input_paths is None else input_paths,
        script_path=script_path,
    )
    return compute_repo_path_content_fingerprint(root, contributor_paths)


def iter_cache_input_paths(
    root: Path,
    boundary_files: Sequence[Path],
    input_paths: Sequence[Path],
    script_path: Path | None = None,
) -> list[Path]:
    """Return cache inputs for one import-boundary scan."""
    inputs: list[Path] = []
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
