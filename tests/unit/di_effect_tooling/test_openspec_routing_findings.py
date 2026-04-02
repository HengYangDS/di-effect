"""Tests for di_effect_tooling.repo.openspec_routing_findings."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.openspec_routing_findings as module
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry

# ============================================================================
# Helpers
# ============================================================================


def _entry(
    *,
    state: str = 'active',
    section: str = 'Modified Capabilities',
    capability: str = 'quality',
    normalized_capability: Optional[str] = 'quality',
    route_resolution: str = 'direct',
    route_resolution_reason: Optional[str] = None,
    route_resolution_candidates: Tuple[str, ...] = (),
    via: Optional[str] = None,
    alias_normalized: bool = False,
    legacy_via_normalized: bool = False,
    historical_rule_normalized: bool = False,
    historical_facet_normalized: bool = False,
    facet_issues: Tuple[str, ...] = (),
) -> ChangeRoutingEntry:
    return ChangeRoutingEntry(
        change_name='demo-change',
        state=state,
        section=section,
        capability=capability,
        normalized_capability=normalized_capability,
        primary_invariant='demo invariant',
        change='demo change',
        reason=None,
        via=via,
        dynamic_facets={},
        facet_issues=facet_issues,
        proposal_path='openspec/changes/demo-change/proposal.md',
        route_resolution=route_resolution,
        route_resolution_reason=route_resolution_reason,
        route_resolution_candidates=route_resolution_candidates,
        historical_facet_normalized=historical_facet_normalized,
        legacy_via_normalized=legacy_via_normalized,
        alias_normalized=alias_normalized,
        historical_rule_normalized=historical_rule_normalized,
    )


# ============================================================================
# Tests
# ============================================================================


def test_routing_findings_for_entries_returns_empty_for_direct_route() -> None:
    findings = module.routing_findings_for_entries((_entry(),))

    assert findings == ()
    assert module.render_routing_findings(findings) == ()


def test_routing_findings_for_entries_emit_active_resolution_and_facet_errors() -> None:
    findings = module.routing_findings_for_entries(
        (
            _entry(
                normalized_capability='',
                route_resolution='unknown',
                facet_issues=('unknown axis `mode`',),
            ),
        )
    )

    assert [finding.code for finding in findings] == [
        'unknown_route',
        'invalid_dynamic_facet_metadata',
    ]
    assert {finding.category for finding in findings} == {
        module.OPENSPEC_ROUTING_FINDING_RESOLUTION,
        module.OPENSPEC_ROUTING_FINDING_FACET,
    }
    assert all(finding.severity == module.OPENSPEC_ROUTING_FINDING_ERROR for finding in findings)
    assert module.render_routing_findings(findings) == (
        'openspec/changes/demo-change/proposal.md: capability `quality` does not resolve to a live capability',
        'openspec/changes/demo-change/proposal.md: capability `quality` has invalid dynamic facet metadata: unknown axis `mode`',
    )


def test_routing_findings_for_entries_emit_normalization_warnings() -> None:
    findings = module.routing_findings_for_entries(
        (
            _entry(
                capability='legacy-validation',
                normalized_capability='openspec-validation',
                route_resolution='alias',
                alias_normalized=True,
            ),
            _entry(
                state='archived',
                capability='agentic',
                normalized_capability='agent-surface-contracts',
                route_resolution='historical-rule',
                historical_rule_normalized=True,
                historical_facet_normalized=True,
            ),
            _entry(
                state='archived',
                capability='legacy-proof',
                normalized_capability='',
                route_resolution='ambiguous-historical',
                route_resolution_reason='multiple proof capabilities match the legacy label',
                route_resolution_candidates=('proof-baseline', 'proof-governance'),
            ),
        )
    )

    assert [finding.code for finding in findings] == [
        'alias_normalized',
        'historical_rule_normalized',
        'historical_facet_normalized',
        'ambiguous_historical_route',
    ]
    assert all(finding.severity == module.OPENSPEC_ROUTING_FINDING_WARNING for finding in findings)
    assert findings[0].normalized_capability == 'openspec-validation'
    assert findings[-1].message.endswith('multiple proof capabilities match the legacy label')


def test_routing_governance_findings_for_entries_emit_active_policy_errors() -> None:
    findings = module.routing_governance_findings_for_entries(
        (
            _entry(
                section='New Capabilities',
                capability='quality',
                normalized_capability='quality',
            ),
            _entry(
                section='New Capabilities',
                capability='legacy-validation',
                normalized_capability='openspec-validation',
                route_resolution='alias',
                alias_normalized=True,
            ),
            _entry(
                capability='legacy-validation',
                normalized_capability='openspec-validation',
                route_resolution='alias',
                alias_normalized=True,
            ),
            _entry(
                capability='governance',
                normalized_capability=None,
                route_resolution='unknown',
            ),
            _entry(
                state='archived',
                section='New Capabilities',
                capability='archived-capability',
                normalized_capability='archived-capability',
            ),
        )
    )

    assert [finding.code for finding in findings] == [
        'existing_capability_marked_new',
        'existing_capability_alias_marked_new',
        'modified_capability_uses_alias',
        'unknown_capability_marked_modified',
    ]
    assert {finding.category for finding in findings} == {
        module.OPENSPEC_ROUTING_FINDING_GOVERNANCE,
    }
    assert all(finding.severity == module.OPENSPEC_ROUTING_FINDING_ERROR for finding in findings)
    assert findings[1].message == (
        'proposal marks alias `legacy-validation` for existing live capability '
        '`openspec-validation` as new'
    )
