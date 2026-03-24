"""Tests for scripts.maintenance.generate_temporal_capacity_report."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from scripts.maintenance import generate_temporal_capacity_report as module

# ============================================================================
# Tests
# ============================================================================


def test_summarize_dispatch_counts_submission_and_failures():
    summary = module._summarize_dispatch(  # noqa: SLF001
        [
            {'dispatch': {'submitted': True, 'workflow_id': 'w1', 'workflow_status': 'Running'}},
            {'dispatch': {'submitted': False, 'reason': 'start_failed'}},
            {'dispatch': {'submitted': False, 'reason': 'start_failed'}},
        ]
    )
    assert summary['submitted_count'] == 1
    assert summary['submission_failure_count'] == 2
    assert summary['submission_failure_reasons'] == {'start_failed': 2}
    assert summary['workflow_status_counts'] == {'Running': 1}


def test_build_derived_metrics_prefers_temporal_report_status_counts():
    derived = module._build_derived_metrics(  # noqa: SLF001
        dispatch_summary={'submitted_count': 4, 'submission_failure_count': 1},
        temporal_report={'dispatch_summary': {'workflow_status_counts': {'Running': 3}}},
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
    profile_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'temporal_report_path = "var/artifacts/autonomy/custom_temporal_runtime_report.json"',
                'autonomy_report_path = "var/artifacts/autonomy/custom_autonomy_runtime_report.json"',
                'dispatch_path = "var/artifacts/autonomy/custom_temporal_dispatch.jsonl"',
                'process_inventory_path = "var/artifacts/autonomy/custom_runtime_process_inventory.json"',
                'report_path = "var/artifacts/autonomy/custom_temporal_capacity_report.json"',
                'max_dispatch_rows = 250',
                'max_running_workflows = 9',
                'max_submission_failure_rate = 0.35',
                'require_process_inventory = true',
                'strict = false',
            ]
        )
        + '\n',
        encoding='utf-8',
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
        assert reloaded._DEFAULTS.dispatch_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_temporal_dispatch.jsonl'
        )
        assert reloaded._DEFAULTS.process_inventory_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_runtime_process_inventory.json'
        )
        assert reloaded._DEFAULTS.report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_temporal_capacity_report.json'
        )
        assert reloaded._DEFAULTS.max_dispatch_rows == 250  # noqa: SLF001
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
