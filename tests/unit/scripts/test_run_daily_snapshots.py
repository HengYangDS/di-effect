"""Tests for scripts.run.run_daily_snapshots."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_daily_snapshots as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_work_tracking_ops_cycle_step_builds_expected_command(monkeypatch):
    calls = []

    def _fake_run_step(  # noqa: PLR0913, ANN001
        name,
        command,
        evidence_suffix,
        *,
        base_evidence_dir,
        evidence,
        env,
        root,
        steps,
        include_evidence_dir,
    ):
        calls.append(
            {
                'name': name,
                'command': list(command),
                'evidence_suffix': evidence_suffix,
                'include_evidence_dir': include_evidence_dir,
            }
        )
        return 0

    monkeypatch.setattr(module, '_run_step', _fake_run_step)
    args = SimpleNamespace(
        include_work_tracking_ops_cycle=True,
        work_tracking_source_provider='youtrack',
        work_tracking_target_provider='gitlab',
        work_tracking_run_master_switch_snapshot=False,
        env_file='.config/env/tools/.env.tools.local',
    )

    exit_code = module._run_work_tracking_ops_cycle_step(  # noqa: SLF001
        args,
        snapshot_id='snap_001',
        base_evidence_dir=Path('var/evidence/snap_001'),
        evidence=SimpleNamespace(),
        env={},
        root=Path('.'),
        steps=[],
    )

    assert exit_code == 0
    assert len(calls) == 1
    assert calls[0]['name'] == 'work_tracking_ops_cycle'
    assert calls[0]['evidence_suffix'] == 'work-tracking-ops-cycle'
    assert calls[0]['include_evidence_dir'] is False
    assert '--run-id' in calls[0]['command']
    assert 'snap_001_ops_cycle' in calls[0]['command']
    assert '--source-provider' in calls[0]['command']
    assert '--target-provider' in calls[0]['command']
    assert '--skip-master-switch-snapshot' in calls[0]['command']
    assert '--env-file' in calls[0]['command']


def test_work_tracking_ops_cycle_step_returns_none_when_disabled(monkeypatch):
    called = {'value': False}

    def _fake_run_step(*args, **kwargs):  # noqa: ANN002, ANN003
        called['value'] = True
        return 0

    monkeypatch.setattr(module, '_run_step', _fake_run_step)
    args = SimpleNamespace(
        include_work_tracking_ops_cycle=False,
        work_tracking_source_provider='',
        work_tracking_target_provider='',
        work_tracking_run_master_switch_snapshot=False,
        env_file='',
    )

    result = module._run_work_tracking_ops_cycle_step(  # noqa: SLF001
        args,
        snapshot_id='snap_002',
        base_evidence_dir=None,
        evidence=SimpleNamespace(),
        env={},
        root=Path('.'),
        steps=[],
    )

    assert result is None
    assert called['value'] is False


def test_run_snapshot_steps_fail_fast_after_work_tracking_failure(monkeypatch):
    calls = []

    def _fake_policy(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('policy')
        return 0

    def _fake_work_tracking(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('work_tracking')
        return 2

    def _fake_golden(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('golden')
        return 0

    def _fake_examples(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('examples')
        return 0

    monkeypatch.setattr(module, '_run_policy_step', _fake_policy)
    monkeypatch.setattr(module, '_run_work_tracking_ops_cycle_step', _fake_work_tracking)
    monkeypatch.setattr(module, '_run_golden_path_step', _fake_golden)
    monkeypatch.setattr(module, '_run_examples_step', _fake_examples)

    exit_code = module._run_snapshot_steps(  # noqa: SLF001
        SimpleNamespace(continue_on_failure=False),
        snapshot_id='snap_003',
        base_evidence_dir=None,
        evidence=SimpleNamespace(),
        env={},
        root=Path('.'),
        steps=[],
    )

    assert exit_code == 2
    assert calls == ['policy', 'work_tracking']


def test_run_snapshot_steps_continue_on_failure_runs_all_steps(monkeypatch):
    calls = []

    def _fake_policy(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('policy')
        return 0

    def _fake_work_tracking(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('work_tracking')
        return 2

    def _fake_golden(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('golden')
        return 0

    def _fake_examples(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append('examples')
        return

    monkeypatch.setattr(module, '_run_policy_step', _fake_policy)
    monkeypatch.setattr(module, '_run_work_tracking_ops_cycle_step', _fake_work_tracking)
    monkeypatch.setattr(module, '_run_golden_path_step', _fake_golden)
    monkeypatch.setattr(module, '_run_examples_step', _fake_examples)

    exit_code = module._run_snapshot_steps(  # noqa: SLF001
        SimpleNamespace(continue_on_failure=True),
        snapshot_id='snap_004',
        base_evidence_dir=None,
        evidence=SimpleNamespace(),
        env={},
        root=Path('.'),
        steps=[],
    )

    assert exit_code == 2
    assert calls == ['policy', 'work_tracking', 'golden', 'examples']


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'daily_snapshots.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'include_work_tracking_ops_cycle = true',
                'env_file = ".config/env/tools/.env.tools.local"',
                'artifacts_dir = "var/artifacts/custom_golden_path"',
                'evidence_tag = "daily"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_DAILY_SNAPSHOTS_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.include_work_tracking_ops_cycle is True  # noqa: SLF001
        assert reloaded._DEFAULTS.env_file == '.config/env/tools/.env.tools.local'  # noqa: SLF001
        assert reloaded._DEFAULTS.artifacts_dir == 'var/artifacts/custom_golden_path'  # noqa: SLF001
        assert reloaded._DEFAULTS.evidence_tag == 'daily'  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_DAILY_SNAPSHOTS_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
