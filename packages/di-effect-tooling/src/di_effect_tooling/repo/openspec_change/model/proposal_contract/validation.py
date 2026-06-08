"""Proposal capability contract validation."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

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
    DynamicFacetCoveragePolicy,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_axes,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_coverage_policy,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation import (
    validate_dynamic_facet_coverage_axes,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation import (
    validate_dynamic_facet_mapping,
)

# ============================================================================
# Public API
# ============================================================================


def validate_proposal_contract(
    *,
    sections: Mapping[str, tuple[ProposalCapabilityEntry, ...]],
    seen_titles: tuple[str, ...],
    parse_errors: tuple[str, ...],
    require_facet_coverage: bool = False,
) -> tuple[str, ...]:
    """Return diagnostics for one parsed proposal capability contract."""
    issues: list[str] = [f'proposal.md {issue}' for issue in parse_errors]
    facet_axes, coverage_policy, facet_policy_issue = _load_facet_validation_state(
        require_facet_coverage=require_facet_coverage,
    )

    for title, entries in sections.items():
        for entry in entries:
            issues.extend(
                validate_proposal_capability_metadata(
                    section=title,
                    capability=entry.capability,
                    metadata=entry.metadata,
                )
            )
            issues.extend(
                _validate_entry_dynamic_facets(
                    entry,
                    facet_axes=facet_axes,
                    coverage_policy=coverage_policy,
                )
            )

    issues.extend(
        f'proposal.md missing {title} section'
        for title in (NEW_CAPABILITIES_SECTION, MODIFIED_CAPABILITIES_SECTION)
        if title not in seen_titles
    )

    if facet_policy_issue is not None:
        issues.append(facet_policy_issue)

    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_facet_validation_state(
    *,
    require_facet_coverage: bool,
) -> tuple[
    dict[str, tuple[str, ...]] | None,
    DynamicFacetCoveragePolicy | None,
    str | None,
]:
    try:
        facet_axes = load_dynamic_facet_axes()
        coverage_policy = load_dynamic_facet_coverage_policy() if require_facet_coverage else None
    except (TypeError, ValueError) as exc:
        return None, None, f'proposal.md dynamic facet policy invalid: {exc}'
    return facet_axes, coverage_policy, None


def _validate_entry_dynamic_facets(
    entry: ProposalCapabilityEntry,
    *,
    facet_axes: Mapping[str, tuple[str, ...]] | None,
    coverage_policy: DynamicFacetCoveragePolicy | None,
) -> list[str]:
    if facet_axes is None:
        return []
    issues = [
        f'capability `{entry.capability}` has invalid dynamic facet metadata: {issue}'
        for issue in validate_dynamic_facet_mapping(entry.dynamic_facets, axes=facet_axes)
    ]
    if coverage_policy is None:
        return issues
    issues.extend(
        f'capability `{entry.capability}` must declare dynamic facet metadata for {issue}'
        for issue in validate_dynamic_facet_coverage_axes(
            entry.dynamic_facets,
            required_coverage_axes=coverage_policy.required_axes,
            authority_axis_groups=coverage_policy.authority_axis_groups,
        )
    )
    return issues
