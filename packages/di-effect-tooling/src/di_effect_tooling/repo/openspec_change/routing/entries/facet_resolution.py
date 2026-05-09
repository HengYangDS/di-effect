"""OpenSpec routing dynamic-facet resolution."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)
from di_effect_tooling.repo.openspec_change.routing.entries.model import _FacetResolution
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation import (
    validate_dynamic_facet_mapping,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_entry_facets(
    entry: ProposalCapabilityEntry,
    *,
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> _FacetResolution:
    """Normalize and validate one entry's facet metadata."""
    mapping: Dict[str, Tuple[str, ...]] = dict(entry.dynamic_facets)
    issues: List[str] = []
    issues.extend(validate_dynamic_facet_mapping(mapping, axes=facet_axes))
    if issues:
        mapping = {}
    return _FacetResolution(
        dynamic_facets={axis: tuple(values) for axis, values in mapping.items()},
        facet_issues=tuple(issues),
    )
