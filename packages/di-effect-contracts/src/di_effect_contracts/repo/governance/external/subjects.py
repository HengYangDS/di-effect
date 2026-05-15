"""External governance subject-map contracts.

Responsibility: model external project subject and owner mappings for governance transitions.
Usage: import from external governance composition before projecting to transition profiles.
Boundary: subject-map normalization only; no project scanning, ownership inference, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class SubjectMap:
    """External project subject and owner mapping."""

    subject_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    owner_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    owner_surfaces: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)


def build_subject_map(
    *,
    subject_ids: object = None,
    owner_refs: object = None,
    owner_surfaces: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> SubjectMap:
    """Build one external subject map."""
    return SubjectMap(
        subject_ids=subject_ids or (),
        owner_refs=owner_refs or (),
        owner_surfaces=owner_surfaces or (),
        metadata=metadata or {},
    )
