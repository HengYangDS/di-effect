"""Tests for canonical policy timing telemetry projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.runtime.execution.result.construction as result_construction
import di_effect_tooling.repo.policy.runtime.execution.timing as module
from tests._json import write_jsonl_documents_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_record_timing_telemetry_projects_outcomes_and_reprobe_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    recorded = {}
    summary = {}
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping_path',
        lambda path, row: recorded.update({'path': path, 'row': row}),
    )
    monkeypatch.setattr(
        module,
        'write_json_mapping',
        lambda path, row, **kwargs: summary.update({'path': path, 'row': row, 'kwargs': kwargs}),
    )
    timings = [
        result_construction.build_policy_step_preflight_cache_hit_result(
            {'label': 'Cached step', 'step_id': 'demo.cached'},
            seconds=0.25,
        ),
        result_construction.build_policy_step_result(
            {'label': 'Failed step', 'step_id': 'demo.failed'},
            seconds=0.5,
            exit_code=3,
            reprobe_state='stable_failure',
        ),
    ]

    exit_code = module._record_timing_telemetry(
        evidence=evidence,
        root=tmp_path,
        policy_mode='fast',
        changed_only=True,
        timings=timings,
        exit_code=3,
    )

    assert exit_code == 3
    assert recorded['path'] == tmp_path / 'var/reports/quality/policy-step-timings.jsonl'
    assert summary['path'] == tmp_path / 'var/reports/quality/policy-performance-summary.json'
    assert summary['row'] == recorded['row']
    assert summary['kwargs'] == {
        'ensure_parent': True,
        'sort_keys': True,
    }
    assert recorded['row']['outcomes'] == {
        'failed': 1,
        'preflight_cache_hit': 1,
    }
    assert recorded['row']['reprobe_states'] == {
        'not_requested': 1,
        'stable_failure': 1,
    }
    assert recorded['row']['cached_steps'] == 1
    assert recorded['row']['executed_steps'] == 1
    assert recorded['row']['failed_steps'] == 1
    assert recorded['row']['cache_state'] == 'partial'
    assert recorded['row']['cache_hit_ratio'] == 0.5
    assert recorded['row']['run_shape'] == 'changed'
    assert recorded['row']['budget_env'] == 'DI_EFFECT_POLICY_FAST_BUDGET_SECONDS'
    assert recorded['row']['budget_enforced'] is False
    assert recorded['row']['performance_baseline'] == {
        'run_shape': 'changed',
        'policy_mode': 'fast',
        'step_count': 2,
        'executed_steps': 1,
        'cache_miss_candidate_steps': 1,
        'cached_steps': 1,
        'failed_steps': 1,
        'cache_state': 'partial',
        'cache_hit_ratio': 0.5,
        'wall_seconds': 0.75,
        'step_sum_seconds': 0.75,
        'budget_seconds': 120.0,
        'budget_env': 'DI_EFFECT_POLICY_FAST_BUDGET_SECONDS',
        'budget_exceeded': False,
    }
    assert recorded['row']['performance_trend']['status'] == 'no_baseline'
    assert recorded['row']['cache_miss_candidate_steps'] == 1
    assert recorded['row']['slowest_executed'][0]['step_id'] == 'demo.failed'
    assert recorded['row']['slowest_cached'][0]['step_id'] == 'demo.cached'


def test_record_timing_telemetry_includes_recent_performance_trend(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    recorded = {}
    summary = {}
    events_path = tmp_path / 'var/reports/quality/policy-step-timings.jsonl'
    write_jsonl_documents_file(
        events_path,
        [
            {
                'event': 'policy_timing',
                'policy_mode': 'full',
                'changed_only': False,
                'run_shape': 'full',
                'wall_seconds': 99.0,
                'cache_hit_ratio': 0.0,
            },
            {
                'event': 'policy_timing',
                'policy_mode': 'fast',
                'changed_only': True,
                'run_shape': 'changed',
                'wall_seconds': 1.0,
                'cache_hit_ratio': 0.25,
            },
            {
                'event': 'policy_timing',
                'policy_mode': 'fast',
                'changed_only': True,
                'run_shape': 'changed',
                'wall_seconds': 2.0,
                'cache_hit_ratio': 0.75,
            },
        ],
        ensure_parent=True,
    )
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping_path',
        lambda path, row: recorded.update({'path': path, 'row': row}),
    )
    monkeypatch.setattr(
        module,
        'write_json_mapping',
        lambda path, row, **kwargs: summary.update({'path': path, 'row': row, 'kwargs': kwargs}),
    )
    timings = [
        result_construction.build_policy_step_result(
            {'label': 'Current step', 'step_id': 'demo.current'},
            seconds=1.2,
            exit_code=0,
        ),
    ]

    exit_code = module._record_timing_telemetry(
        evidence=evidence,
        root=tmp_path,
        policy_mode='fast',
        changed_only=True,
        timings=timings,
        wall_seconds=1.2,
        exit_code=0,
    )

    assert exit_code == 0
    assert summary['row'] == recorded['row']
    assert recorded['row']['performance_trend'] == {
        'window_size': 20,
        'comparable_runs': 2,
        'current_wall_seconds': 1.2,
        'previous_wall_seconds': 2.0,
        'window_avg_wall_seconds': 1.5,
        'best_wall_seconds': 1.0,
        'worst_wall_seconds': 2.0,
        'wall_seconds_delta_from_previous': -0.8,
        'wall_seconds_delta_ratio_from_previous': -0.4,
        'wall_seconds_delta_from_window_avg': -0.3,
        'wall_seconds_delta_ratio_from_window_avg': -0.2,
        'cache_hit_ratio_window_avg': 0.5,
        'cache_hit_ratio_delta_from_window_avg': -0.5,
        'status': 'improved',
    }


def test_record_timing_budget_uses_wall_seconds_for_parallel_runs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    recorded = {}
    monkeypatch.setenv('DI_EFFECT_POLICY_FAST_BUDGET_SECONDS', '1')
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping_path',
        lambda path, row: recorded.update({'path': path, 'row': row}),
    )
    timings = [
        result_construction.build_policy_step_result(
            {'label': 'Parallel shard A', 'step_id': 'demo.a'},
            seconds=10.0,
            exit_code=0,
        ),
        result_construction.build_policy_step_result(
            {'label': 'Parallel shard B', 'step_id': 'demo.b'},
            seconds=10.0,
            exit_code=0,
        ),
    ]

    exit_code = module._record_timing_telemetry(
        evidence=evidence,
        root=tmp_path,
        policy_mode='fast',
        changed_only=True,
        timings=timings,
        wall_seconds=0.5,
        exit_code=0,
    )

    assert exit_code == 0
    assert recorded['row']['total_seconds'] == 20.0
    assert recorded['row']['wall_seconds'] == 0.5
    assert recorded['row']['budget_exceeded'] is False
    assert messages == []


def test_record_timing_budget_exceeded_is_advisory_without_enforcement(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    monkeypatch.setenv('DI_EFFECT_POLICY_FAST_BUDGET_SECONDS', '1')
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping_path',
        lambda _path, _row: None,
    )
    timings = [
        result_construction.build_policy_step_result(
            {'label': 'Slow step', 'step_id': 'demo.slow'},
            seconds=2.0,
            exit_code=0,
        ),
    ]

    exit_code = module._record_timing_telemetry(
        evidence=evidence,
        root=tmp_path,
        policy_mode='fast',
        changed_only=True,
        timings=timings,
        wall_seconds=2.0,
        exit_code=0,
    )

    assert exit_code == 0
    assert messages == [
        'ADVISORY: policy timing budget exceeded: wall=2.00s step_sum=2.00s '
        'budget=1.00s mode=fast budget_env=DI_EFFECT_POLICY_FAST_BUDGET_SECONDS'
    ]


def test_record_timing_budget_enforcement_fails_clean_run(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    monkeypatch.setenv('DI_EFFECT_POLICY_FAST_BUDGET_SECONDS', '1')
    monkeypatch.setenv('DI_EFFECT_POLICY_PERF_ENFORCE', '1')
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping_path',
        lambda _path, _row: None,
    )
    timings = [
        result_construction.build_policy_step_result(
            {'label': 'Slow clean step', 'step_id': 'demo.slow'},
            seconds=2.0,
            exit_code=0,
        ),
    ]

    exit_code = module._record_timing_telemetry(
        evidence=evidence,
        root=tmp_path,
        policy_mode='fast',
        changed_only=True,
        timings=timings,
        wall_seconds=2.0,
        exit_code=0,
    )

    assert exit_code == 2
    assert messages == [
        'WARN: policy timing budget exceeded: wall=2.00s step_sum=2.00s '
        'budget=1.00s mode=fast budget_env=DI_EFFECT_POLICY_FAST_BUDGET_SECONDS',
        'Enforcing policy timing budget via DI_EFFECT_POLICY_PERF_ENFORCE=1 (exit=2).',
    ]


def test_emit_timing_summary_includes_cache_baseline() -> None:
    messages, emit = capture_message_sink()
    evidence = TestNamespace(messages=messages, emit=emit)
    timings = [
        result_construction.build_policy_step_preflight_cache_hit_result(
            {'label': 'Cached step', 'step_id': 'demo.cached'},
            seconds=0.25,
        ),
        result_construction.build_policy_step_result(
            {'label': 'Executed step', 'step_id': 'demo.executed'},
            seconds=0.75,
            exit_code=0,
        ),
    ]

    module._emit_timing_summary(  # noqa: SLF001
        evidence,
        timings,
        wall_seconds=0.8,
    )

    assert messages[0] == 'Policy timing total: wall=0.80s step_sum=1.00s across 2 step(s).'
    assert (
        messages[1] == 'Policy performance baseline: cache=1/2 (50.0%) wall=0.80s step_sum=1.00s.'
    )
    assert messages[2] == 'Policy cache execution mix: executed=1 cached=1 cache_miss_candidates=1.'
