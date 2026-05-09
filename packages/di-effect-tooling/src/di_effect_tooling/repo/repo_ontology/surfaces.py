"""Repo ontology surface-alignment helpers.

Responsibility: resolve the best matching RepoOS surface for one repository path token.
Usage: import from RepoOS validation or rendering helpers that need surface lookup.
Boundary: pure in-memory path matching only; no validation policy or rendering output logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceRole
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Public API
# ============================================================================


def path_aligns_with_surfaces(path: str, surfaces: Sequence[RepoSurfaceRole]) -> bool:
    """Return whether one path token aligns with at least one declared surface."""
    return best_surface_for_path(path, surfaces) is not None


def best_surface_for_path(
    path: str,
    surfaces: Sequence[RepoSurfaceRole],
) -> Optional[RepoSurfaceRole]:
    """Return the most specific matching surface for one path token."""
    token = normalize_rel_path(path)
    matches = []
    for surface in surfaces:
        surface_path = surface.path
        if surface_path == '.':
            if '/' not in token:
                matches.append(surface)
            continue
        if token == surface_path:
            matches.append(surface)
            continue
        if token.startswith(surface_path + '/'):
            matches.append(surface)
            continue
        if surface_path.startswith(token + '/'):
            matches.append(surface)
            continue
    if not matches:
        return None
    return sorted(matches, key=lambda item: len(item.path), reverse=True)[0]
