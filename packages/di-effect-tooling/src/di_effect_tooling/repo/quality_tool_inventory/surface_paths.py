"""Concrete surface-path owner for quality-tool inventory."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Set

from di_effect_tooling.repo.runtime.surface_registry.catalog import (
    TRACKED_CANONICAL_SURFACE_SOURCE_PATHS,
)
from di_effect_tooling.repo.runtime.surface_registry.projection import (
    canonical_surface_module_source_path,
)

from ._surface_core import _REPO_PYTHON_SOURCE_SUFFIX
from ._surface_core import _clean_token
from ._surface_core import _first_allowed_path
from ._surface_core import _first_repo_source_path
from ._surface_core import _is_repo_python_source_path
from ._surface_core import _normalize_residue_token
from ._surface_core import _package_module_residue_path_candidates
from ._surface_core import _package_module_token
from ._surface_core import _path_allowed
from ._surface_core import _residue_path_candidates
from ._surface_core import _residue_path_to_module_token
from ._surface_core import _resolve_command_plane_source_alias
from ._surface_core import _resolve_projected_surface_path
from ._surface_core import _resolve_residue_package_source_alias

# ============================================================================
# Public API
# ============================================================================


def normalize_residue_token(token: str) -> str:
    """Normalize one residue module or path token into a repo-relative path."""
    return _normalize_residue_token(token)


def module_token_to_residue_path(
    token: str,
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    """Convert one repo module token into its canonical repo-relative executable path."""
    return _first_allowed_path(
        (
            *_package_module_residue_path_candidates(token),
            *_residue_path_candidates(token),
        ),
        known_paths=known_paths,
        root=root,
    )


def residue_path_to_module_token(token: str) -> str:
    """Convert one repo-relative residue path into its canonical `python -m` token."""
    return _residue_path_to_module_token(token)


def collect_repo_residue_paths(_root: Path) -> Set[str]:
    """Return noncanonical projection residues.

    The root command tree is no longer an active surface, so the inventory
    only reports package-backed command-plane sources.
    """
    return set()


def collect_repo_surface_paths(root: Path) -> Set[str]:
    """Return tracked executable command-plane surface paths."""
    surface_paths = {
        source_path
        for source_path in TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
        if (root / source_path).is_file()
    }
    return {
        resolve_repo_surface_path(path, known_paths=surface_paths, root=root) or path
        for path in surface_paths
    }


def resolve_repo_residue_path(
    token: str,
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    """Resolve one module or path token to a repo-relative executable source path."""
    return _first_repo_source_path(
        (
            module_token_to_residue_path(token, known_paths=known_paths, root=root),
            _normalize_residue_token(token),
        ),
        known_paths=known_paths,
        root=root,
    )


def resolve_repo_surface_path(
    token: str,
    *,
    known_paths: Optional[Set[str]] = None,
    root: Optional[Path] = None,
) -> str:
    """Resolve one module, tool id, surface id, or path token to a repo-relative surface path."""
    cleaned = _clean_token(token)
    if not cleaned:
        return ''
    module_token = _package_module_token(cleaned)
    for resolved in (
        (_resolve_command_plane_source_alias(cleaned, known_paths=known_paths, root=root)),
        (
            _first_allowed_path(
                (
                    canonical_surface_module_source_path(module_token),
                    *_package_module_residue_path_candidates(module_token),
                ),
                known_paths=known_paths,
                root=root,
            )
            if module_token
            else ''
        ),
        (
            _resolve_residue_package_source_alias(cleaned, known_paths=known_paths, root=root)
            if root is not None and cleaned.startswith('packages/')
            else ''
        ),
        resolve_repo_residue_path(cleaned, known_paths=known_paths, root=root),
    ):
        if resolved:
            return resolved
    normalized = _normalize_residue_token(cleaned)
    if not _is_repo_python_source_path(normalized):
        return ''
    if cleaned.startswith('di_effect_tooling.repo.commands.') and not cleaned.endswith(
        _REPO_PYTHON_SOURCE_SUFFIX
    ):
        return normalized if _path_allowed(normalized, known_paths, root=root) else ''
    return _resolve_projected_surface_path(normalized, known_paths=known_paths, root=root) or (
        normalized if _path_allowed(normalized, known_paths, root=root) else ''
    )
