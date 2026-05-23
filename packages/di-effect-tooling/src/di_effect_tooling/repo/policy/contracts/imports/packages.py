"""Package-import contract logic.

Responsibility: Implement core scan and fingerprinting logic for package-import contracts.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: Repo scanning, AST analysis, and fingerprinting; no direct CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.repo.package.boundaries.imports.cache_inputs as package_import_contracts_cache_inputs
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import safe_resolve
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_cache_key as fingerprint_cache_key,
)
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_repo_path_content_fingerprint,
)

# ============================================================================
# Public API
# ============================================================================


def resolve_selected_package_records(
    root: Path,
    package_records: Sequence[PackageRecord],
    requested_paths: Sequence[Path] | None,
) -> list[PackageRecord]:
    """Resolve package records for full or scoped package-import scans."""
    if not requested_paths:
        return list(package_records)
    resolved_records: list[PackageRecord] = []
    seen: set[Path] = set()
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        if not candidate.exists():
            continue
        package = _resolve_requested_package_record(candidate, package_records)
        if package is None:
            continue
        package_key = safe_resolve(package.directory)
        if package_key in seen:
            continue
        seen.add(package_key)
        resolved_records.append(package)
    return resolved_records


def cache_key(package_dirs: Sequence[Path], *, root: Path | None = None) -> str:
    """Return a stable cache key for a package-directory set."""
    return fingerprint_cache_key(package_dirs, root=root)


def compute_fingerprint(
    root: Path,
    package_dirs: Sequence[Path],
    input_paths: Sequence[Path] | None = None,
    script_path: Path | None = None,
) -> str | None:
    """Compute a stable fingerprint for a package-import scan run."""
    contributor_paths = _iter_cache_input_paths(
        root,
        package_dirs,
        (
            package_import_contracts_cache_inputs.PACKAGE_IMPORT_CONTRACTS_CACHE_INPUT_PATHS
            if input_paths is None
            else input_paths
        ),
        script_path=script_path,
    )
    return compute_repo_path_content_fingerprint(root, contributor_paths)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_requested_package_record(
    path: Path,
    package_records: Sequence[PackageRecord],
) -> PackageRecord | None:
    resolved = safe_resolve(path)
    for package in package_records:
        try:
            resolved.relative_to(safe_resolve(package.directory))
            return package
        except ValueError:
            continue
    return None


def _iter_cache_input_paths(
    root: Path,
    package_dirs: Sequence[Path],
    input_paths: Sequence[Path],
    script_path: Path | None = None,
) -> list[Path]:
    inputs: list[Path] = []
    seen: set[Path] = set()

    def _add(path: Path) -> None:
        resolved = safe_resolve(path)
        if not resolved.exists() or resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for package_dir in package_dirs:
        resolved_dir = safe_resolve(package_dir)
        _add(resolved_dir / 'pyproject.toml')
        src_dir = resolved_dir / 'src'
        if not src_dir.is_dir():
            continue
        for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
            _add(path)

    for rel_path in input_paths:
        _add(root / rel_path)

    if script_path is not None:
        _add(script_path)

    return sorted(inputs)
