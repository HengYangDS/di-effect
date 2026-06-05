"""Tests for routing snapshot payload shape."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_change.routing.snapshot.build as module

# ============================================================================
# Tests
# ============================================================================


def test_build_routing_snapshot_payload_shapes_final_document() -> None:
    signal = module.RoutingSignal(
        capability='openspec-validation',
        family='spec-governance',
        owner_object='repo-openspec-validation-layer',
        primary_invariant='repo-local validation',
        routing_question='validation?',
        decision_axes=('surface',),
        active_count=1,
        archived_count=0,
        total_count=1,
        last_seen_change='demo-change',
        last_seen_state='active',
        last_seen_proposal_path='openspec/changes/demo-change/proposal.md',
    )
    snapshot = module._RoutingSnapshotAccumulator(
        missing_change_entries=[{'capability': 'openspec-validation'}],
        invalid_facet_entries=[
            {'capability': 'openspec-validation', 'state': 'active'},
            {'capability': 'openspec-validation', 'state': 'archived'},
        ],
        unresolved_routes=[{'capability': 'retired-validation'}],
        entries_without_change=1,
        entries_with_facets=1,
    )

    payload = module._build_routing_snapshot_payload(
        signals=(signal,),
        snapshot=snapshot,
        summary={'resolved_entries': 1},
        family_coverage=[{'family': 'spec-governance'}],
        facet_axes=[{'axis': 'surface'}],
        facet_pressure={
            'decision_axis_gaps': [{'capability': 'openspec-validation'}],
            'recommendation_gaps': [],
            'unused_declared_axes': [{'axis': 'support_status'}],
            'profile_repair_candidates': [{'action': 'review_facet_axis_retention'}],
        },
        topology_health={
            'resolution_issue_counts': {'unknown_routes': 1, 'invalid_facet_entries': 1}
        },
        residual_governance={'archive_facet_metadata': {'archived_invalid_facet_entries': 1}},
    )

    assert payload == {
        'summary': {'resolved_entries': 1},
        'signals': [module._build_signal_payload(signal)],
        'history_gaps': {
            'live_capabilities_without_history': [],
            'entries_without_change': [{'capability': 'openspec-validation'}],
        },
        'family_coverage': [{'family': 'spec-governance'}],
        'facet_coverage': {'axes': [{'axis': 'surface'}]},
        'facet_pressure': {
            'decision_axis_gaps': [{'capability': 'openspec-validation'}],
            'recommendation_gaps': [],
            'unused_declared_axes': [{'axis': 'support_status'}],
            'profile_repair_candidates': [{'action': 'review_facet_axis_retention'}],
        },
        'facet_issue_inventory': {
            'active_invalid_facet_entries': 1,
            'archived_invalid_facet_entries': 1,
            'invalid_facet_entries': 2,
            'detail_key': 'facet_issues',
            'handling': 'active-repair-archived-inventory',
        },
        'facet_issues': [
            {'capability': 'openspec-validation', 'state': 'active'},
            {'capability': 'openspec-validation', 'state': 'archived'},
        ],
        'topology_health': {
            'resolution_issue_counts': {'unknown_routes': 1, 'invalid_facet_entries': 1}
        },
        'residual_governance': {'archive_facet_metadata': {'archived_invalid_facet_entries': 1}},
        'unresolved_routes': [{'capability': 'retired-validation'}],
    }
