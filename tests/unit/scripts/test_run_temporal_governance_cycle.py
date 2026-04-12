"""Tests for scripts.maintenance.run_temporal_governance_cycle."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from types import SimpleNamespace

from scripts.maintenance import manage_temporal_runtime
from scripts.maintenance import run_temporal_governance_cycle as module
from tests._toml import write_toml_mapping_text_file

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


def test_run_uses_shared_execution_report_contract(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_stage_commands',
        lambda **_kwargs: [  # noqa: ARG005
            {
                'stage': 'governance_bootstrap',
                'label': 'bootstrap',
                'command': ['python', '-m', 'demo.bootstrap'],
            },
            {
                'stage': 'governance_reporting',
                'label': 'report',
                'command': ['python', '-m', 'demo.report'],
            },
        ],
    )

    def _fake_timed(command, **_kwargs):
        if command[-1] == 'demo.report':
            return SimpleNamespace(
                returncode=3,
                stdout='broken',
                stderr='trace',
                elapsed=4.5,
                timed_out=False,
            )
        return SimpleNamespace(
            returncode=0,
            stdout='ok',
            stderr='',
            elapsed=1.25,
            timed_out=False,
        )

    monkeypatch.setattr(module, 'run_timed_command', _fake_timed)
    captured = {}
    monkeypatch.setattr(
        module,
        'write_json_mapping',
        lambda path, payload, **kwargs: captured.update(  # noqa: ARG005
            {'path': path, 'payload': payload}
        ),
    )
    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            profile='weekly',
            fail_fast=False,
            report_path='var/artifacts/autonomy/temporal-governance-cycle.json',
        )
    )
    assert code == 1
    payload = captured['payload']
    assert payload['status'] == 'failed'
    assert payload['judgment'] == 'failed'
    assert payload['reason'] == 'stage_failed'
    assert payload['source'] == 'scripts.maintenance.run_temporal_governance_cycle'
    assert payload['ok'] is False
    assert len(payload['records']) == 2
    assert payload['records'][0]['stage'] == 'governance_bootstrap'
    assert payload['records'][0]['label'] == 'bootstrap'
    assert payload['records'][0]['status'] == 'success'
    assert payload['records'][1]['label'] == 'report'
    assert payload['records'][1]['reason'] == 'command_failed'
    assert float(payload['records'][1]['elapsed_seconds']) == 4.5
    assert len(payload['failed']) == 1


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    runtime_profile_path = tmp_path / 'manage_temporal_runtime.toml'
    write_toml_mapping_text_file(
        runtime_profile_path,
        '\n'.join(
            [
                '[defaults]',
                'action = "status"',
                'compose_file = ""',
                'env_file = ""',
                'project_name = ""',
                'required_services = ""',
                'report_path = "var/artifacts/autonomy/custom_temporal_runtime_report.json"',
                'runtime_fact_path = ""',
                'max_runtime_fact_rows = 50',
                'max_runtime_fact_age_hours = 24',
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
    )
    cycle_profile_path = tmp_path / 'run_temporal_governance_cycle.toml'
    write_toml_mapping_text_file(
        cycle_profile_path,
        '\n'.join(
            [
                '[defaults]',
                'profile = "weekly"',
                'fail_fast = false',
                'report_path = "var/artifacts/autonomy/custom_temporal_governance_cycle_report.json"',
            ]
        )
        + '\n',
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
