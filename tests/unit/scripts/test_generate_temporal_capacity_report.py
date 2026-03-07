"""Tests for scripts.maintenance.generate_temporal_capacity_report."""

# ============================================================================
# Imports
# ============================================================================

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
