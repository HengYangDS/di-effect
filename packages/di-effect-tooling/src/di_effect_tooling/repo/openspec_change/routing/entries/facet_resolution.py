"""OpenSpec routing dynamic-facet resolution."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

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
    facet_axes: Mapping[str, tuple[str, ...]],
) -> _FacetResolution:
    """Normalize and validate one entry's facet metadata."""
    mapping: dict[str, tuple[str, ...]] = dict(entry.dynamic_facets)
    issues: list[str] = []
    issues.extend(validate_dynamic_facet_mapping(mapping, axes=facet_axes))
    if issues:
        mapping = {}
    return _FacetResolution(
        dynamic_facets={axis: tuple(values) for axis, values in mapping.items()},
        facet_issues=tuple(issues),
    )
