"""Tests for di_effect_tooling.repo.openspec_changed.routing_surface_aggregate."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_changed.routing_surface_aggregate as module
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding

# ============================================================================
# Helpers
# ============================================================================


def _entry(
    *,
    capability: str,
    normalized_capability: str,
) -> ChangeRoutingEntry:
    return ChangeRoutingEntry(
        change_name='demo-change',
        state='active',
        section='Modified Capabilities',
        capability=capability,
        normalized_capability=normalized_capability,
        subject='demo-subject',
        reuse='extend',
        primary_invariant='demo invariant',
        change='demo change',
        reason=None,
        via=None,
        dynamic_facets={},
        facet_issues=(),
        proposal_path='openspec/changes/demo-change/proposal.md',
        route_resolution='direct',
        route_resolution_reason=None,
        route_resolution_candidates=(),
        historical_facet_normalized=False,
        legacy_via_normalized=False,
        alias_normalized=False,
        historical_rule_normalized=False,
    )


def _finding(
    *,
    category: str,
    code: str,
    severity: str,
) -> OpenSpecRoutingFinding:
    return OpenSpecRoutingFinding(
        proposal_path='openspec/changes/demo-change/proposal.md',
        change_name='demo-change',
        state='active',
        capability='demo-capability',
        normalized_capability='demo-capability',
        severity=severity,
        category=category,
        code=code,
        message='demo message',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_changed_routing_surface_aggregate_flattens_surfaces() -> None:
    aggregate = module.OpenSpecChangedRoutingSurfaceAggregate(
        routing_surfaces=(
            OpenSpecChangeRoutingSurface(
                entries=(_entry(capability='quality', normalized_capability='quality'),),
                governance_findings=(
                    _finding(
                        category='governance',
                        code='existing_capability_marked_new',
                        severity='error',
                    ),
                ),
                findings=(
                    _finding(
                        category='normalization',
                        code='alias_normalized',
                        severity='warning',
                    ),
                ),
            ),
            OpenSpecChangeRoutingSurface(
                entries=(
                    _entry(
                        capability='openspec-validation',
                        normalized_capability='openspec-validation',
                    ),
                ),
            ),
        )
    )

    assert [entry.capability for entry in aggregate.entries] == [
        'quality',
        'openspec-validation',
    ]
    assert [finding.code for finding in aggregate.governance_findings] == [
        'existing_capability_marked_new',
    ]
    assert [finding.code for finding in aggregate.findings] == ['alias_normalized']
