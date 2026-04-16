"""Tests for scripts.maintenance.generate_temporal_capacity_report."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from scripts.maintenance import generate_temporal_capacity_report as module
from tests._json import write_jsonl_documents_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_summarize_runtime_facts_counts_submission_and_failures():
    summary = module._summarize_runtime_facts(  # noqa: SLF001
        [
            {'runtime_fact_submitted': True, 'workflow_id': 'w1', 'workflow_status': 'Running'},
            {'runtime_fact_submitted': False, 'runtime_fact_reason': 'start_failed'},
            {'runtime_fact_submitted': False, 'runtime_fact_reason': 'start_failed'},
        ]
    )
    assert summary['submitted_count'] == 1
    assert summary['submission_failure_count'] == 2
    assert summary['submission_failure_reasons'] == {'start_failed': 2}
    assert summary['workflow_status_counts'] == {'Running': 1}


def test_summarize_runtime_facts_accepts_top_level_schedule_payload_shape():
    summary = module._summarize_runtime_facts(  # noqa: SLF001
        [
            {
                'job_name': 'learning_tune',
                'workflow_id': 'w2',
                'workflow_status': 'Completed',
                'source_status': 'scheduled_execution',
                'submitted_at': '2026-04-11T00:00:00Z',
            }
        ]
    )
    assert summary['submitted_count'] == 1
    assert summary['submission_failure_count'] == 0
    assert summary['workflow_ids'] == ['w2']
    assert summary['workflow_status_counts'] == {'Completed': 1}


def test_summarize_runtime_facts_ignores_static_schedule_payload_without_submission_time():
    summary = module._summarize_runtime_facts(  # noqa: SLF001
        [
            {
                'job_name': 'learning_tune',
                'workflow_id': 'w2',
                'source_status': 'scheduled_execution',
            }
        ]
    )
    assert summary['submitted_count'] == 0
    assert summary['submission_failure_count'] == 1
    assert summary['submission_failure_reasons'] == {'unknown': 1}


def test_read_runtime_rows_prefers_temporal_chronicle(monkeypatch, tmp_path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    runtime_fact_path = tmp_path / 'runtime_facts.jsonl'
    resolve_runtime_fact_rows = module.chronicle_runtime.resolve_runtime_fact_rows
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.chronicle_runtime,
        'resolve_runtime_fact_rows',
        lambda **kwargs: resolve_runtime_fact_rows(**kwargs, primary_root=tmp_path),
    )
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'job_name': 'learning-tune',
                'workflow_id': 'wf-1',
                'runtime_fact_submitted': True,
                'runtime_fact_submitted_at': '2099-01-01T00:00:00Z',
            }
        ],
        ensure_parent=True,
    )
    runtime_fact_path.write_text(
        '{"runtime_fact_submitted":false,"runtime_fact_reason":"legacy_should_not_win"}\n',
        encoding='utf-8',
    )

    rows, resolution = module._read_runtime_rows(runtime_fact_path, max_rows=20)  # noqa: SLF001

    assert len(rows) == 1
    assert rows[0]['type'] == 'kernel.chronicle'
    assert resolution['source'] == 'chronicle'
    assert resolution['path'] == chronicle_path
    assert resolution['available'] is True
    assert resolution['fallback_used'] is False
    summary = module._summarize_runtime_facts(rows)  # noqa: SLF001
    assert summary['submitted_count'] == 1
    assert summary['submission_failure_count'] == 0


def test_build_derived_metrics_prefers_temporal_report_status_counts():
    derived = module._build_derived_metrics(  # noqa: SLF001
        runtime_fact_summary={'submitted_count': 4, 'submission_failure_count': 1},
        temporal_report={'runtime_fact_summary': {'workflow_status_counts': {'Running': 3}}},
    )
    assert derived['submission_attempt_count'] == 5
    assert derived['running_workflow_count'] == 3
    assert 0.19 < derived['submission_failure_rate'] < 0.21


def test_collect_issues_flags_health_and_threshold_regressions():
    issues = module._collect_issues(  # noqa: SLF001
        service_summary={
            'temporal_all_required_running': False,
            'temporal_all_required_healthy': False,
            'autonomy_all_required_running': True,
            'autonomy_all_required_healthy': False,
        },
        derived={
            'running_workflow_count': 8,
            'submission_failure_rate': 0.4,
        },
        max_running_workflows=5,
        max_submission_failure_rate=0.2,
    )
    assert 'temporal_required_services_not_running' in issues
    assert 'temporal_required_services_unhealthy' in issues
    assert 'autonomy_required_services_unhealthy' in issues
    assert 'temporal_running_workflows_exceeded' in issues
    assert 'temporal_submission_failure_rate_exceeded' in issues


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'generate_temporal_capacity_report.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'temporal_report_path = "var/artifacts/autonomy/custom_temporal_runtime_report.json"',
                'autonomy_report_path = "var/artifacts/autonomy/custom_autonomy_runtime_report.json"',
                'runtime_fact_path = "var/artifacts/autonomy/custom_temporal_runtime_facts.jsonl"',
                'process_inventory_path = "var/artifacts/autonomy/custom_runtime_process_inventory.json"',
                'report_path = "var/artifacts/autonomy/custom_temporal_capacity_report.json"',
                'max_runtime_fact_rows = 250',
                'max_running_workflows = 9',
                'max_submission_failure_rate = 0.35',
                'require_process_inventory = true',
                'strict = false',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv(
        'DI_EFFECT_GENERATE_TEMPORAL_CAPACITY_REPORT_PROFILE_PATH',
        str(profile_path),
    )
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.temporal_report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_temporal_runtime_report.json'
        )
        assert reloaded._DEFAULTS.autonomy_report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_autonomy_runtime_report.json'
        )
        assert reloaded._DEFAULTS.runtime_fact_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_temporal_runtime_facts.jsonl'
        )
        assert reloaded._DEFAULTS.process_inventory_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_runtime_process_inventory.json'
        )
        assert reloaded._DEFAULTS.report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_temporal_capacity_report.json'
        )
        assert reloaded._DEFAULTS.max_runtime_fact_rows == 250  # noqa: SLF001
        assert reloaded._DEFAULTS.max_running_workflows == 9  # noqa: SLF001
        assert reloaded._DEFAULTS.max_submission_failure_rate == 0.35  # noqa: SLF001
        assert reloaded._DEFAULTS.require_process_inventory is True  # noqa: SLF001
        assert reloaded._DEFAULTS.strict is False  # noqa: SLF001
    finally:
        monkeypatch.delenv(
            'DI_EFFECT_GENERATE_TEMPORAL_CAPACITY_REPORT_PROFILE_PATH',
            raising=False,
        )
        importlib.reload(reloaded)
