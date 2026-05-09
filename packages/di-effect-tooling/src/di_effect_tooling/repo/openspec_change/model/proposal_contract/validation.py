"""Proposal capability contract validation."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    validate_proposal_capability_metadata,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_axes,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation import (
    validate_dynamic_facet_mapping,
)

# ============================================================================
# Public API
# ============================================================================


def validate_proposal_contract(
    *,
    sections: Mapping[str, Tuple[ProposalCapabilityEntry, ...]],
    seen_titles: Tuple[str, ...],
    parse_errors: Tuple[str, ...],
) -> Tuple[str, ...]:
    """Return diagnostics for one parsed proposal capability contract."""
    issues: List[str] = [f'proposal.md {issue}' for issue in parse_errors]
    facet_axes = None
    facet_policy_issue = None

    try:
        facet_axes = load_dynamic_facet_axes()
    except (TypeError, ValueError) as exc:
        facet_policy_issue = f'proposal.md dynamic facet policy invalid: {exc}'

    for title, entries in sections.items():
        for entry in entries:
            issues.extend(
                validate_proposal_capability_metadata(
                    section=title,
                    capability=entry.capability,
                    metadata=entry.metadata,
                )
            )
            if facet_axes is None:
                continue
            for issue in validate_dynamic_facet_mapping(entry.dynamic_facets, axes=facet_axes):
                issues.append(
                    f'capability `{entry.capability}` has invalid dynamic facet metadata: {issue}'
                )

    for title in (NEW_CAPABILITIES_SECTION, MODIFIED_CAPABILITIES_SECTION):
        if title not in seen_titles:
            issues.append(f'proposal.md missing {title} section')

    if facet_policy_issue is not None:
        issues.append(facet_policy_issue)

    return tuple(issues)
