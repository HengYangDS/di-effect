"""Tests for scripts.maintenance.run_temporal_governance_cycle."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from scripts.maintenance import manage_temporal_runtime
from scripts.maintenance import run_temporal_governance_cycle as module

# ============================================================================
# Tests
# ============================================================================


def test_stage_commands_cover_temporal_governance_cycle_stages_for_unattended_profile():
    commands = module._stage_commands(profile='unattended')  # noqa: SLF001
    stages = {str(row['stage']) for row in commands}
    assert stages == {
        'governance_bootstrap',
        'runtime_resilience',
        'temporal_capacity',
        'observability',
        'governance_reporting',
    }
    assert any(row['label'] == 'check temporal runtime governance' for row in commands)
    assert any(row['label'] == 'generate temporal capacity report' for row in commands)
    assert any(row['label'] == 'capture runtime process inventory' for row in commands)


def test_stage_commands_monthly_includes_process_audit_and_boundary_checks():
    commands = module._stage_commands(profile='monthly')  # noqa: SLF001
    audit_row = next(row for row in commands if row['label'] == 'audit process lifecycle strict')
    boundary_row = next(row for row in commands if row['label'] == 'check execution boundary')
    spec_row = next(row for row in commands if row['label'] == 'check spec delta')
    assert '--strict' in audit_row['command']
    assert 'scripts.checks.check_execution_boundary' in ' '.join(boundary_row['command'])
    assert 'scripts.checks.check_spec_deltas' in ' '.join(spec_row['command'])


def test_normalize_profile_aliases_and_validation():
    assert module._normalize_profile('weekly') == 'weekly'  # noqa: SLF001
    assert module._normalize_profile('month') == 'monthly'  # noqa: SLF001
    assert module._normalize_profile('') == 'unattended'  # noqa: SLF001


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    runtime_profile_path = tmp_path / 'manage_temporal_runtime.toml'
    runtime_profile_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'action = "status"',
                'compose_file = ""',
                'env_file = ""',
                'project_name = ""',
                'required_services = ""',
                'report_path = "var/artifacts/autonomy/custom_temporal_runtime_report.json"',
                'dispatch_report_path = ""',
                'max_dispatch_rows = 50',
                'max_dispatch_age_hours = 24',
                'max_running_workflows = 5',
                'max_timed_out_workflows = 0',
                'max_submission_failure_rate = 0.2',
                'temporal_address = "temporal:7233"',
                'temporal_namespace = ""',
                'temporal_task_queue = "di-effect-command"',
                'temporal_namespace_retention = "168h"',
                'temporal_namespace_description = "di-effect autonomous runtime namespace"',
                'temporal_namespace_owner_email = "platform@di-effect.local"',
                'temporal_namespace_data = "managed_by:di-effect,runtime:autonomy,scope:service"',
                'probe_task_queue_pollers = true',
                'min_workflow_pollers = 1',
                'min_activity_pollers = 1',
                'allow_noncanonical_namespace = false',
                'probe_default_namespace = true',
                'docker_timeout_seconds = 120',
                'require_running = true',
                'require_healthy = true',
                'probe_cluster_health = true',
                'probe_workflow_status = true',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    cycle_profile_path = tmp_path / 'run_temporal_governance_cycle.toml'
    cycle_profile_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'profile = "weekly"',
                'fail_fast = false',
                'report_path = "var/artifacts/autonomy/custom_temporal_governance_cycle_report.json"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_MANAGE_TEMPORAL_RUNTIME_PROFILE_PATH', str(runtime_profile_path))
    monkeypatch.setenv(
        'DI_EFFECT_RUN_TEMPORAL_GOVERNANCE_CYCLE_PROFILE_PATH',
        str(cycle_profile_path),
    )
    reloaded_runtime = importlib.reload(manage_temporal_runtime)
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.profile == 'weekly'  # noqa: SLF001
        assert reloaded._DEFAULTS.fail_fast is False  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom_temporal_governance_cycle_report.json'
        )
        doctor_row = next(
            row
            for row in reloaded._stage_commands(profile='weekly')  # noqa: SLF001
            if row['label'] == 'doctor temporal runtime'
        )
        assert (
            doctor_row['command'][-1]
            == 'var/artifacts/autonomy/custom_temporal_runtime_report.json'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_MANAGE_TEMPORAL_RUNTIME_PROFILE_PATH', raising=False)
        monkeypatch.delenv(
            'DI_EFFECT_RUN_TEMPORAL_GOVERNANCE_CYCLE_PROFILE_PATH',
            raising=False,
        )
        importlib.reload(reloaded_runtime)
        importlib.reload(reloaded)
