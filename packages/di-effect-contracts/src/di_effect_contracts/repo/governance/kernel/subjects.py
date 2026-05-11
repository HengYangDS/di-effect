"""Governance-kernel subject contracts.

Responsibility: define and normalize governed subject facts for transition planning.
Usage: import from governance effects or adapters that resolve repository subjects.
Boundary: subject row construction and coercion only; no planning, proof selection, IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend

from .normalization import first_source_value
from .normalization import metadata_mapping
from .normalization import normalize_token_tuple

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceSubject:
    """Resolved governed subject facts for transition planning."""

    subject_id: str
    owner_surface: str
    contract_ids: Tuple[str, ...] = field(factory=tuple, converter=normalize_token_tuple)
    proof_set_ids: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_token_tuple,
    )
    metadata: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize subject identifiers."""
        subject_id = str(self.subject_id or '').strip()
        if not subject_id:
            raise ValueError('subject_id is required')
        object.__setattr__(self, 'subject_id', subject_id)
        object.__setattr__(self, 'owner_surface', str(self.owner_surface or '').strip())


def build_governance_subject(
    *,
    subject_id: str,
    owner_surface: str = '',
    contract_ids: object = None,
    proof_set_ids: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> GovernanceSubject:
    """Build a normalized governed subject row."""
    return GovernanceSubject(
        subject_id=subject_id,
        owner_surface=owner_surface,
        contract_ids=contract_ids or (),
        proof_set_ids=proof_set_ids or (),
        metadata=metadata or {},
    )


def normalize_governance_subjects(rows: object) -> Tuple[GovernanceSubject, ...]:
    """Return normalized governed subjects from objects or mapping rows."""
    if not isinstance(rows, (list, tuple)):
        return ()
    return tuple(coerce_governance_subject(row) for row in rows)


def coerce_governance_subject(value: object) -> GovernanceSubject:
    """Return one normalized governed subject from a subject object or mapping row."""
    if isinstance(value, GovernanceSubject):
        return value
    return build_governance_subject(
        subject_id=str(first_source_value(value, 'subject_id', 'id') or '').strip(),
        owner_surface=str(first_source_value(value, 'owner_surface', 'owner') or '').strip(),
        contract_ids=first_source_value(value, 'contract_ids'),
        proof_set_ids=first_source_value(value, 'proof_set_ids'),
        metadata=metadata_mapping(value),
    )


def coerce_governance_subjects(
    value: Iterable[object],
) -> Tuple[GovernanceSubject, ...]:
    """Return normalized governed subjects from an iterable subject source."""
    return tuple(coerce_governance_subject(row) for row in value)
