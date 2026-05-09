"""Tests for OpenSpec routing finding projection owner."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.openspec_change.routing.findings.model as finding_model
import di_effect_tooling.repo.openspec_change.routing.findings.projection as module
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry

# ============================================================================
# Private Helpers
# ============================================================================


def build_entry(
    *,
    change_name: str = 'demo-change',
    proposal_path: str = 'openspec/changes/demo-change/proposal.md',
    state: str = 'active',
    section: str = 'Modified Capabilities',
    capability: str = 'quality',
    normalized_capability: Optional[str] = 'quality',
    subject: Optional[str] = None,
    reuse: Optional[str] = 'extend',
    route_resolution: str = 'direct',
    facet_issues: Tuple[str, ...] = (),
) -> ChangeRoutingEntry:
    """Build one routing entry test value."""
    resolved_subject = subject or f'{capability}-subject'
    return ChangeRoutingEntry(
        change_name=change_name,
        state=state,
        section=section,
        capability=capability,
        normalized_capability=normalized_capability,
        subject=resolved_subject,
        reuse=reuse,
        primary_invariant='demo invariant',
        change='demo change',
        reason=None,
        dynamic_facets={},
        facet_issues=facet_issues,
        proposal_path=proposal_path,
        route_resolution=route_resolution,
    )


# ============================================================================
# Tests
# ============================================================================


def test_routing_findings_for_entries_returns_empty_for_direct_route() -> None:
    findings = module.routing_findings_for_entries((build_entry(),))

    assert findings == ()
    assert finding_model.render_routing_findings(findings) == ()


def test_routing_governance_findings_for_entries_emit_active_policy_errors() -> None:
    findings = module.routing_governance_findings_for_entries(
        (
            build_entry(
                section='New Capabilities',
                capability='quality',
                normalized_capability='quality',
                reuse='new',
            ),
            build_entry(
                capability='governance',
                normalized_capability=None,
                reuse='extend',
                route_resolution='unknown',
            ),
            build_entry(
                state='archived',
                section='New Capabilities',
                capability='archived-capability',
                normalized_capability='archived-capability',
                reuse='new',
            ),
        )
    )

    assert [finding.code for finding in findings] == [
        'existing_capability_marked_new',
        'unknown_capability_marked_modified',
    ]
    assert {finding.category for finding in findings} == {
        finding_model.OPENSPEC_ROUTING_FINDING_GOVERNANCE,
    }
    assert all(
        finding.severity == finding_model.OPENSPEC_ROUTING_FINDING_ERROR for finding in findings
    )


def test_routing_governance_findings_for_entries_reject_reuse_decision_conflicts() -> None:
    findings = module.routing_governance_findings_for_entries(
        (
            build_entry(
                section='New Capabilities',
                capability='output-governance',
                normalized_capability=None,
                reuse='reuse',
            ),
            build_entry(
                capability='quality',
                reuse='new',
            ),
        )
    )

    assert [finding.code for finding in findings] == [
        'new_capability_declares_reuse',
        'modified_capability_declares_new',
    ]


def test_routing_governance_findings_for_entries_reject_subject_split_within_change() -> None:
    findings = module.routing_governance_findings_for_entries(
        (
            build_entry(
                capability='proof-lane-execution',
                normalized_capability='proof-lane-execution',
                subject='fast-proof-runtime',
            ),
            build_entry(
                capability='control-plane-coordination',
                normalized_capability='control-plane-coordination',
                subject='fast-proof-runtime',
            ),
        )
    )

    assert [finding.code for finding in findings] == ['subject_split_across_capabilities']
    assert findings[0].message == (
        'subject `fast-proof-runtime` routes to multiple capability owners in active change '
        '`demo-change`: `control-plane-coordination`, `proof-lane-execution`; one subject must '
        'resolve to one owner surface'
    )


def test_routing_workspace_governance_findings_for_entries_reject_cross_change_subject_overlap() -> (
    None
):
    findings = module.routing_workspace_governance_findings_for_entries(
        (
            build_entry(
                capability='runtime-readiness',
                normalized_capability='runtime-readiness',
                subject='retired-work-tracking-docstrings',
            ),
            build_entry(
                change_name='second-change',
                proposal_path='openspec/changes/second-change/proposal.md',
                capability='runtime-readiness',
                normalized_capability='runtime-readiness',
                subject='retired-work-tracking-docstrings',
                route_resolution='direct',
            ),
        )
    )

    assert [finding.code for finding in findings] == ['subject_reused_across_active_changes']
    assert findings[0].message == (
        'subject `retired-work-tracking-docstrings` appears in multiple active changes: '
        '`demo-change` -> `runtime-readiness`, `second-change` -> `runtime-readiness`; '
        'merge the work or split the subject boundary before implementation'
    )


def test_routing_diagnostic_findings_for_entry_emit_active_resolution_and_facet_errors() -> None:
    findings = module.routing_diagnostic_findings_for_entry(
        build_entry(
            normalized_capability='',
            route_resolution='unknown',
            facet_issues=('unknown axis `mode`',),
        )
    )

    assert [finding.code for finding in findings] == [
        'unknown_route',
        'invalid_dynamic_facet_metadata',
    ]
    assert {finding.category for finding in findings} == {
        finding_model.OPENSPEC_ROUTING_FINDING_RESOLUTION,
        finding_model.OPENSPEC_ROUTING_FINDING_FACET,
    }
    assert all(
        finding.severity == finding_model.OPENSPEC_ROUTING_FINDING_ERROR for finding in findings
    )
    assert finding_model.render_routing_findings(findings) == (
        'openspec/changes/demo-change/proposal.md: capability `quality` does not resolve to a live capability',
        'openspec/changes/demo-change/proposal.md: capability `quality` has invalid dynamic facet metadata: unknown axis `mode`',
    )


def test_routing_diagnostic_findings_for_entry_emit_archived_resolution_warning() -> None:
    findings = module.routing_diagnostic_findings_for_entry(
        build_entry(
            state='archived',
            capability='retired-quality',
            normalized_capability=None,
            route_resolution='unknown',
        )
    )

    assert [finding.code for finding in findings] == ['unknown_route']
    assert findings[0].severity == finding_model.OPENSPEC_ROUTING_FINDING_WARNING


def test_routing_governance_findings_for_entry_rejects_existing_capability_marked_new() -> None:
    findings = module.routing_governance_findings_for_entry(
        build_entry(
            section='New Capabilities',
            capability='openspec-validation',
            normalized_capability='openspec-validation',
            reuse='extract',
        )
    )

    assert [finding.code for finding in findings] == ['existing_capability_marked_new']
    assert findings[0].message == 'proposal marks existing capability `openspec-validation` as new'


def test_subject_owner_findings_reject_subject_split_within_change() -> None:
    findings = module.subject_owner_findings(
        (
            build_entry(
                capability='proof-lane-execution',
                normalized_capability='proof-lane-execution',
                subject='fast-proof-runtime',
            ),
            build_entry(
                capability='control-plane-coordination',
                normalized_capability='control-plane-coordination',
                subject='fast-proof-runtime',
            ),
        )
    )

    assert [finding.code for finding in findings] == ['subject_split_across_capabilities']


def test_subject_overlap_findings_reject_cross_change_subject_overlap() -> None:
    findings = module.subject_overlap_findings(
        (
            build_entry(
                capability='runtime-readiness',
                normalized_capability='runtime-readiness',
                subject='retired-work-tracking-docstrings',
            ),
            build_entry(
                change_name='second-change',
                proposal_path='openspec/changes/second-change/proposal.md',
                capability='runtime-readiness',
                normalized_capability='runtime-readiness',
                subject='retired-work-tracking-docstrings',
            ),
        )
    )

    assert [finding.code for finding in findings] == ['subject_reused_across_active_changes']
