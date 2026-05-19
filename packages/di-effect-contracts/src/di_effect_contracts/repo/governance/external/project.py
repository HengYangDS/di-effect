"""External project profile contracts.

Responsibility: model external project shape and command surfaces for governance transitions.
Usage: import from external governance composition before projecting to transition profiles.
Boundary: project-profile normalization only; no project scanning, command execution, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.map_backend import MapBackend
from di_effect_foundation.runtime.map_backend import map_backend

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProjectProfile:
    """External project shape and command-surface profile."""

    profile_id: str
    repo_kind: str = ''
    root_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    language_constraints: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    command_surfaces: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize project profile identity."""
        profile_id = normalize_transition_runtime_text(self.profile_id) or 'project.default'
        object.__setattr__(self, 'profile_id', profile_id)
        object.__setattr__(self, 'repo_kind', normalize_transition_runtime_text(self.repo_kind))


def build_project_profile(
    *,
    profile_id: str = '',
    repo_kind: str = '',
    root_refs: object = None,
    language_constraints: object = None,
    command_surfaces: object = None,
    metadata: Mapping[str, object] | None = None,
) -> ProjectProfile:
    """Build one external project profile."""
    return ProjectProfile(
        profile_id=profile_id,
        repo_kind=repo_kind,
        root_refs=root_refs or (),
        language_constraints=language_constraints or (),
        command_surfaces=command_surfaces or (),
        metadata=metadata or {},
    )
