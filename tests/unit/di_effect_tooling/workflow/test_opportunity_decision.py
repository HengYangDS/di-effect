"""Tests for di_effect_tooling.workflow.opportunity.decision."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.workflow.opportunity.reporting as opportunity_reporting
from di_effect_tooling.workflow.opportunity.decision import ProjectedFieldSpec
from di_effect_tooling.workflow.opportunity.decision import RankedSelectionProfile
from di_effect_tooling.workflow.opportunity.decision import build_filter_trace
from di_effect_tooling.workflow.opportunity.decision import build_linear_utility
from di_effect_tooling.workflow.opportunity.decision import build_list_field_values_resolver
from di_effect_tooling.workflow.opportunity.decision import build_mapping_projection
from di_effect_tooling.workflow.opportunity.decision import build_ranked_selection_details_resolver
from di_effect_tooling.workflow.opportunity.decision import build_selection_trace
from di_effect_tooling.workflow.opportunity.decision import resolve_utility_payload
from di_effect_tooling.workflow.opportunity.decision import select_ranked_items
from di_effect_tooling.workflow.opportunity.reporting import apply_stability_profile
from di_effect_tooling.workflow.opportunity.reporting import average_numeric_field
from di_effect_tooling.workflow.opportunity.reporting import build_overlap_metrics
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload
from di_effect_tooling.workflow.opportunity.reporting import build_windowed_report_payload
from di_effect_tooling.workflow.opportunity.reporting import count_field_occurrences

# ============================================================================
# Tests
# ============================================================================


def test_build_linear_utility_normalizes_terms_and_scales() -> None:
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


def test_build_selection_trace_keeps_non_empty_reasons_and_details() -> None:
    utility = build_linear_utility(positive_terms={'score': 12}, scale=1.0)
    trace = build_selection_trace(
        selected_by=['priority_rank', '', ' principle_coverage:DRY '],
        utility=utility,
        details={'rank': 1, 'top': 5},
    )
    assert trace['selected_by'] == ['priority_rank', ' principle_coverage:DRY ']
    assert float(trace['utility_score']) == 12.0
    assert trace['details'] == {'rank': 1, 'top': 5}


def test_build_filter_trace_contains_reason_and_utility_score() -> None:
    trace = build_filter_trace(
        reason='below_confidence',
        utility={'utility_score': 7.25},
        details={'threshold': 0.45},
    )
    assert trace['reason'] == 'below_confidence'
    assert float(trace['utility_score']) == 7.25
    assert trace['details'] == {'threshold': 0.45}


def test_build_mapping_projection_supports_fallbacks_coercion_and_precision() -> None:
    payload = build_mapping_projection(
        {
            'score': '7',
            'effective_threshold': 3.0,
            'flags': ['ssot'],
            'promotion_ready': False,
            'raw': {'source': 'catalog'},
            'provider_status': {'ready': True},
        },
        static_fields={'policy': 'kernel'},
        field_specs=(
            ProjectedFieldSpec(name='score', kind='int'),
            ProjectedFieldSpec(name='effective_threshold', kind='number'),
            ProjectedFieldSpec(
                name='utility_score',
                kind='float',
                fallback_keys=('score',),
                precision=3,
            ),
            ProjectedFieldSpec(name='flags', kind='list'),
            ProjectedFieldSpec(name='promotion_ready', kind='bool', default=True),
            ProjectedFieldSpec(name='confidence', kind='float', default=0.625, precision=2),
            ProjectedFieldSpec(name='title', kind='str', default=''),
            ProjectedFieldSpec(name='provider_status', kind='mapping'),
            ProjectedFieldSpec(name='raw'),
        ),
    )

    assert payload == {
        'policy': 'kernel',
        'score': 7,
        'effective_threshold': 3,
        'utility_score': 7.0,
        'flags': ['ssot'],
        'promotion_ready': False,
        'confidence': 0.62,
        'title': '',
        'provider_status': {'ready': True},
        'raw': {'source': 'catalog'},
    }


def test_ranked_selection_detail_and_list_resolvers_project_stable_fields() -> None:
    item = {
        'score': '7',
        'priority_score': 11,
        'principles': ['SSOT', 'MECE'],
    }
    details_resolver = build_ranked_selection_details_resolver(
        static_fields={'policy': 'core'},
        int_fields=('priority_score', 'score'),
        list_fields=('principles',),
    )
    list_resolver = build_list_field_values_resolver('principles')

    assert details_resolver(item, 2, 5) == {
        'rank': 2,
        'top': 5,
        'policy': 'core',
        'priority_score': 11,
        'score': 7,
        'principles': ['SSOT', 'MECE'],
    }
    assert list_resolver(item) == ['SSOT', 'MECE']
    assert list_resolver({'principles': 'SSOT'}) == ()


def test_select_ranked_items_supports_coverage_and_selection_trace_details() -> None:
    rows = [
        {'key': 'k-solid', 'score': 100, 'principles': ['SOLID']},
        {'key': 'k-ssot', 'score': 20, 'principles': ['SSOT']},
        {'key': 'k-mece', 'score': 19, 'principles': ['MECE']},
        {'key': 'k-residue', 'score': 5, 'principles': ['No-Residue']},
        {'key': 'k-obsolete', 'score': 4, 'principles': ['No-Obsolete']},
    ]
    selected = select_ranked_items(
        rows,
        top=5,
        profile=RankedSelectionProfile(
            item_key_resolver=lambda item: str(item.get('key') or ''),
            item_sort_key=lambda item: (-int(item.get('score') or 0), str(item.get('key') or '')),
            default_selected_by=('priority_rank',),
            selection_details_resolver=build_ranked_selection_details_resolver(),
            selected_by_field='selected_by',
            seed_first_reason='top_score_seed',
            fill_reason='rank_fill',
            coverage_order=('SSOT', 'MECE', 'No-Residue', 'No-Obsolete'),
            coverage_values_resolver=build_list_field_values_resolver('principles'),
            coverage_reason_builder='principle_coverage:{0}'.format,
        ),
    )
    assert [item['key'] for item in selected] == [
        'k-solid',
        'k-ssot',
        'k-mece',
        'k-residue',
        'k-obsolete',
    ]
    by_key = {item['key']: item for item in selected}
    assert by_key['k-solid']['selected_by'] == ['top_score_seed']
    assert by_key['k-ssot']['selected_by'] == ['principle_coverage:SSOT']
    assert by_key['k-residue']['selected_by'] == ['principle_coverage:No-Residue']
    assert by_key['k-obsolete']['selection_trace']['details'] == {'rank': 5, 'top': 5}


def test_resolve_utility_payload_prefers_explicit_then_payload_then_fallback() -> None:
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


def test_apply_stability_profile_reuses_previous_runs_and_profile_rule() -> None:
    rows = [{'id': 'opp-1', 'score': 12}]
    previous_payload = {'opportunities': [{'id': 'opp-1', 'stability_runs': 2}]}

    apply_stability_profile(
        rows,
        previous_payload=previous_payload,
        item_key_resolver=lambda item: str(item.get('id') or ''),
        promotion_ready_resolver=lambda item, stability_runs: (
            stability_runs >= 3 and int(item.get('score') or 0) >= 10
        ),
    )

    assert rows[0]['stability_runs'] == 3
    assert rows[0]['promotion_ready'] is True


def test_build_overlap_metrics_tracks_new_resolved_and_persistent() -> None:
    metrics = build_overlap_metrics(
        [
            {'id': 'opp-1'},
            {'id': 'opp-2'},
            {'id': ''},
        ],
        previous_payload={'opportunities': [{'id': 'opp-2'}, {'id': 'opp-3'}]},
        item_key_resolver=lambda item: str(item.get('id') or ''),
    )

    assert metrics == {
        'current_count': 2,
        'new_count': 1,
        'resolved_count': 1,
        'persistent_count': 1,
    }


def test_count_field_occurrences_counts_each_value_once_per_row() -> None:
    counts = count_field_occurrences(
        [
            {'signals': ['a', 'b', 'a']},
            {'signals': ['b', 'c']},
            {'signals': 'invalid'},
        ],
        values_resolver=lambda row: (
            list(row.get('signals', [])) if isinstance(row.get('signals'), list) else []
        ),
        defaults=('d',),
    )

    assert counts == {
        'a': 1,
        'b': 2,
        'c': 1,
        'd': 0,
    }


def test_average_numeric_field_ignores_non_numeric_values() -> None:
    average = average_numeric_field(
        [
            {'score': 10},
            {'score': 14.0},
            {'score': 'bad'},
            {'score': True},
        ],
        'score',
        precision=2,
    )

    assert average == 12.0


def test_build_windowed_report_payload_projects_envelope_and_inputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(opportunity_reporting, 'utc_now', lambda: '2099-01-01T00:00:00Z')

    payload = build_windowed_report_payload(
        {
            'window_days': '14',
            'profile': 'supervised',
            'target_success': 0.72,
            'min_samples': '8',
        },
        str_fields=('profile',),
        int_fields=('min_samples',),
        float_fields=('target_success',),
        input_source={
            'chronicle_path': 'var/system/chronicle.jsonl',
            'chronicle_resolution': {'path': 'var/system/chronicle.jsonl'},
        },
        input_str_fields=('chronicle_path',),
        input_mapping_fields=('chronicle_resolution',),
        static_fields={'metrics': {'samples': 3}},
    )

    assert payload == {
        'generated_at': '2099-01-01T00:00:00Z',
        'window_days': 14,
        'profile': 'supervised',
        'target_success': 0.72,
        'min_samples': 8,
        'metrics': {'samples': 3},
        'inputs': {
            'chronicle_path': 'var/system/chronicle.jsonl',
            'chronicle_resolution': {'path': 'var/system/chronicle.jsonl'},
        },
    }


def test_build_report_payload_projects_generated_at_without_window_days(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(opportunity_reporting, 'utc_now', lambda: '2099-01-02T00:00:00Z')

    payload = build_report_payload(
        {
            'apply': True,
            'profile': 'sync',
        },
        bool_fields=('apply',),
        str_fields=('profile',),
        input_source={
            'policy_json': 'policy.json',
            'policy_loaded': True,
        },
        input_str_fields=('policy_json',),
        input_bool_fields=('policy_loaded',),
        static_fields={'metrics': {'failed_actions': 1}},
    )

    assert payload == {
        'generated_at': '2099-01-02T00:00:00Z',
        'apply': True,
        'profile': 'sync',
        'metrics': {'failed_actions': 1},
        'inputs': {
            'policy_json': 'policy.json',
            'policy_loaded': True,
        },
    }
