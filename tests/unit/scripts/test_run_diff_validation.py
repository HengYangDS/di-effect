"""Tests for scripts.maintenance.run_diff_validation."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.maintenance import run_diff_validation as diff_validation

# ============================================================================
# Tests
# ============================================================================


def test_run_diff_validation_reports_failed_steps(monkeypatch, tmp_path):
    monkeypatch.setattr(diff_validation, 'repo_root', lambda: tmp_path)

    def _fake_exec_step(*, root, name, command):  # noqa: ANN001
        _ = (root, command)
        exit_code = 1 if name == 'changed_tests' else 0
        return {
            'name': name,
            'exit_code': exit_code,
            'command': list(command),
            'stdout': '',
            'stderr': '',
            'started_at': '2026-01-01T00:00:00Z',
            'finished_at': '2026-01-01T00:00:00Z',
        }

    monkeypatch.setattr(diff_validation, '_exec_step', _fake_exec_step)
    args = SimpleNamespace(
        run_policy=True,
        run_tests=True,
        tests_fast=True,
        tests_workers=3,
        changed_only=True,
        report_path='var/artifacts/autonomy/diff_validation_report.json',
    )
    code = diff_validation._run(args)  # noqa: SLF001
    assert code == 1
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'diff_validation_report.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['status'] == 'failed'
    assert int(payload['failed_steps']) == 1
    changed_step = next(step for step in payload['steps'] if step['name'] == 'changed_tests')
    assert changed_step['command'][-2:] == ['--workers', '3']


def test_run_diff_validation_handles_no_steps(monkeypatch, tmp_path):
    monkeypatch.setattr(diff_validation, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        run_policy=False,
        run_tests=False,
        tests_fast=True,
        tests_workers=4,
        changed_only=True,
        report_path='var/artifacts/autonomy/diff_validation_report.json',
    )
    code = diff_validation._run(args)  # noqa: SLF001
    assert code == 0
