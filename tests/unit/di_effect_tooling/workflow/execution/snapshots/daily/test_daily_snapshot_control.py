"""Tests for daily snapshot workflow control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.workflow.execution.snapshots.daily.control as module
from di_effect_tooling.workflow.execution.snapshots.daily.planning import DailySnapshotStep
from tests._factories import default_args
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.evidence import capture_evidence_session

# ============================================================================
# Test Data
# ============================================================================

_DAILY_SNAPSHOT_ARG_DEFAULTS = {
    'snapshot_id': None,
    'evidence_tag': 'daily',
    'skip_policy': False,
    'include_work_tracking_sync': True,
    'skip_golden_path': False,
    'include_examples': True,
    'include_e2e': False,
    'continue_on_failure': True,
    'verbose_output': False,
    'evidence_dir': 'var/evidence/daily',
}


def _step(name: str) -> DailySnapshotStep:
    return DailySnapshotStep(
        name=name,
        command=('python', name),
        evidence_suffix=name.replace('_', '-'),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_snapshot_steps_fail_fast_after_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    planned_steps = [_step('policy'), _step('work_tracking'), _step('golden'), _step('examples')]

    monkeypatch.setattr(module, 'make_evidence_execute', lambda evidence: object())
    monkeypatch.setattr(
        module,
        '_run_step',
        lambda step, **kwargs: (
            calls.append(step.name)
            or {'policy': 0, 'work_tracking': 2}.get(
                step.name,
                0,
            )
        ),
    )

    exit_code = module._run_snapshot_steps(  # noqa: SLF001
        planned_steps,
        base_evidence_dir=None,
        evidence=TestNamespace(emit=lambda *_args, **_kwargs: None),
        env={},
        root=Path(),
        steps=[],
        continue_on_failure=False,
    )

    assert exit_code == 2
    assert calls == ['policy', 'work_tracking']


def test_run_snapshot_steps_continue_on_failure_runs_all_steps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    planned_steps = [_step('policy'), _step('work_tracking'), _step('golden'), _step('examples')]

    monkeypatch.setattr(module, 'make_evidence_execute', lambda evidence: object())
    monkeypatch.setattr(
        module,
        '_run_step',
        lambda step, **kwargs: (
            calls.append(step.name)
            or {'policy': 0, 'work_tracking': 2}.get(
                step.name,
                0,
            )
        ),
    )

    exit_code = module._run_snapshot_steps(  # noqa: SLF001
        planned_steps,
        base_evidence_dir=None,
        evidence=TestNamespace(emit=lambda *_args, **_kwargs: None),
        env={},
        root=Path(),
        steps=[],
        continue_on_failure=True,
    )

    assert exit_code == 2
    assert calls == ['policy', 'work_tracking', 'golden', 'examples']


def test_run_daily_snapshots_writes_summary_and_finalizes_evidence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir)
    finalize_calls = []
    assumption_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(module, 'build_snapshot_steps', lambda args, snapshot_id: [])
    monkeypatch.setattr(module, '_run_snapshot_steps', lambda planned_steps, **kwargs: 0)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda root: {})
    monkeypatch.setattr(
        module, 'record_assumption', lambda *args, **kwargs: assumption_calls.append(kwargs)
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )
    monkeypatch.setattr(module, 'normalize_execution_id', lambda value, default: 'snap_001')
    monkeypatch.setattr(module, 'utc_now_token', lambda separator, suffix: 'auto_token')

    code = module.run_daily_snapshots(
        default_args(
            _DAILY_SNAPSHOT_ARG_DEFAULTS,
            snapshot_id=None,
            verbose_output=True,
            evidence_dir=str(evidence_dir),
        ),
        root=tmp_path,
    )

    assert code == 0
    assert assumption_calls
    assert messages == ['snapshot_id=snap_001', f'evidence_dir={evidence_dir}']
    assert finalize_calls[0]['exit_code'] == 0
    assert finalize_calls[0]['extra']['snapshot_id'] == 'snap_001'

    summary = load_json_mapping_file(evidence_dir / 'daily-snapshot.json')
    assert summary['snapshot_id'] == 'snap_001'
    assert summary['steps'] == []
