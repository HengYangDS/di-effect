"""Tests for OpenSpec routing residual governance payloads."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_change.routing.snapshot.build as module

# ============================================================================
# Private Helpers
# ============================================================================


def _signal(*, capability: str, total_count: int) -> module.RoutingSignal:
    return module.RoutingSignal(
        capability=capability,
        family='spec-governance',
        owner_object='owner',
        primary_invariant='invariant',
        routing_question='question?',
        decision_axes=('surface',),
        active_count=0,
        archived_count=total_count,
        total_count=total_count,
        last_seen_change=None,
        last_seen_state=None,
        last_seen_proposal_path=None,
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_residual_governance_separates_archive_and_adoption_signals() -> None:
    payload = module._build_residual_governance(
        (
            _signal(capability='openspec-validation', total_count=2),
            _signal(capability='evidence-thresholds', total_count=0),
        ),
        invalid_facet_entries=[
            {'state': 'archived', 'capability': 'openspec-validation'},
            {'state': module.ACTIVE_CHANGE_STATE, 'capability': 'openspec-validation'},
        ],
        unresolved_routes=[{'capability': 'retired-validation'}],
        facet_pressure={
            'profile_repair_candidates': [{'action': 'review_recommended_facet'}],
        },
    )

    assert payload == {
        'archive_facet_metadata': {
            'archived_invalid_facet_entries': 1,
            'active_invalid_facet_entries': 1,
            'handling': 'preserve-archive-text',
            'ssot': '.config/tooling/repo/openspec_dynamic_facets.toml',
        },
        'live_capability_adoption': {
            'capabilities_without_history': ['evidence-thresholds'],
            'count': 1,
            'handling': 'adoption-signal',
            'ssot': 'openspec/specs/<capability>/spec.md',
        },
        'profile_repair_state': {
            'profile_repair_candidates': 1,
            'unresolved_routes': 1,
            'handling': 'separate-from-residual-governance',
        },
    }
