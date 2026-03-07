"""Tests for di_effect_tooling.workflow.opportunity_decision."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.workflow.opportunity_decision import build_filter_trace
from di_effect_tooling.workflow.opportunity_decision import build_linear_utility
from di_effect_tooling.workflow.opportunity_decision import build_selection_trace
from di_effect_tooling.workflow.opportunity_decision import resolve_utility_payload

# ============================================================================
# Tests
# ============================================================================


def test_build_linear_utility_normalizes_terms_and_scales():
    payload = build_linear_utility(
        positive_terms={
            'task': 2,
            'text': '3',
            'neg': -5,
            '': 1,
            'invalid': 'x',
        },
        penalty_terms={
            'risk': 1.5,
            'noise': -2.0,
        },
    )
    assert payload['positive_terms'] == {'neg': 0.0, 'task': 2.0, 'text': 3.0}
    assert payload['penalty_terms'] == {'noise': 0.0, 'risk': 1.5}
    assert float(payload['positive_total']) == 5.0
    assert float(payload['penalty_total']) == 1.5
    assert float(payload['raw']) == 3.5
    assert float(payload['utility_score']) == 350.0


def test_build_selection_trace_keeps_non_empty_reasons_and_details():
    utility = build_linear_utility(positive_terms={'score': 12}, scale=1.0)
    trace = build_selection_trace(
        selected_by=['priority_rank', '', ' principle_coverage:DRY '],
        utility=utility,
        details={'rank': 1, 'top': 5},
    )
    assert trace['selected_by'] == ['priority_rank', ' principle_coverage:DRY ']
    assert float(trace['utility_score']) == 12.0
    assert trace['details'] == {'rank': 1, 'top': 5}


def test_build_filter_trace_contains_reason_and_utility_score():
    trace = build_filter_trace(
        reason='below_confidence',
        utility={'utility_score': 7.25},
        details={'threshold': 0.45},
    )
    assert trace['reason'] == 'below_confidence'
    assert float(trace['utility_score']) == 7.25
    assert trace['details'] == {'threshold': 0.45}


def test_resolve_utility_payload_prefers_explicit_then_payload_then_fallback():
    explicit = resolve_utility_payload(
        utility={'utility_score': 5.5, 'source': 'payload'},
        utility_score='8.25',
        fallback_positive_terms={'score': 3},
        fallback_score=1.0,
    )
    assert float(explicit['utility_score']) == 8.25
    assert float(explicit['utility']['utility_score']) == 8.25

    payload = resolve_utility_payload(
        utility={'utility_score': 6.0, 'source': 'payload'},
        utility_score=None,
        fallback_positive_terms={'score': 3},
        fallback_score=1.0,
    )
    assert float(payload['utility_score']) == 6.0
    assert float(payload['utility']['utility_score']) == 6.0

    fallback = resolve_utility_payload(
        utility={},
        utility_score=None,
        fallback_positive_terms={'score': 2.5},
        fallback_score=2.5,
    )
    assert float(fallback['utility_score']) == 2.5
    assert float(fallback['utility']['utility_score']) == 2.5
