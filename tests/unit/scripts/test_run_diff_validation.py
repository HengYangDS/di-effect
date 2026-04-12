"""Tests for scripts.maintenance.run_diff_validation."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from types import SimpleNamespace

from scripts.maintenance import run_diff_validation as diff_validation
from tests._json import load_json_mapping_file
from tests._toml import write_toml_mapping_text_file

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
        tests_fallback='none',
        tests_working_tree_scope=True,
        tests_changed_files_manifest='var/artifacts/autonomy/verifier_changed_files_manifest.txt',
        changed_only=True,
        report_path='var/artifacts/autonomy/diff_validation_report.json',
    )
    code = diff_validation._run(args)  # noqa: SLF001
    assert code == 1
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'diff_validation_report.json'
    payload = load_json_mapping_file(report)
    assert payload['status'] == 'failed'
    assert int(payload['failed_steps']) == 1
    changed_step = next(step for step in payload['steps'] if step['name'] == 'changed_tests')
    changed_command = list(changed_step['command'])
    assert '--workers' in changed_command
    workers_idx = changed_command.index('--workers')
    assert changed_command[workers_idx + 1] == '3'
    assert '--fallback' in changed_command
    fallback_idx = changed_command.index('--fallback')
    assert changed_command[fallback_idx + 1] == 'none'
    assert '--working-tree-scope' in changed_command
    assert '--changed-files-manifest' in changed_command
    manifest_idx = changed_command.index('--changed-files-manifest')
    assert (
        changed_command[manifest_idx + 1]
        == 'var/artifacts/autonomy/verifier_changed_files_manifest.txt'
    )


def test_run_diff_validation_handles_no_steps(monkeypatch, tmp_path):
    monkeypatch.setattr(diff_validation, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        run_policy=False,
        run_tests=False,
        tests_fast=True,
        tests_workers=4,
        tests_fallback='none',
        tests_working_tree_scope=True,
        tests_changed_files_manifest=None,
        changed_only=True,
        report_path='var/artifacts/autonomy/diff_validation_report.json',
    )
    code = diff_validation._run(args)  # noqa: SLF001
    assert code == 0


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'run_diff_validation.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'run_policy = false',
                'run_tests = true',
                'tests_fast = false',
                'tests_workers = 6',
                'tests_fallback = "unit"',
                'tests_working_tree_scope = false',
                'tests_changed_files_manifest = "var/artifacts/autonomy/custom/changed.txt"',
                'changed_only = false',
                'report_path = "var/artifacts/autonomy/custom/diff_validation_report.json"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_DIFF_VALIDATION_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(diff_validation)
    try:
        assert reloaded._DEFAULTS.run_policy is False  # noqa: SLF001
        assert reloaded._DEFAULTS.run_tests is True  # noqa: SLF001
        assert reloaded._DEFAULTS.tests_fast is False  # noqa: SLF001
        assert reloaded._DEFAULTS.tests_workers == 6  # noqa: SLF001
        assert reloaded._DEFAULTS.tests_fallback == 'unit'  # noqa: SLF001
        assert reloaded._DEFAULTS.tests_working_tree_scope is False  # noqa: SLF001
        assert reloaded._DEFAULTS.tests_changed_files_manifest == (  # noqa: SLF001
            'var/artifacts/autonomy/custom/changed.txt'
        )
        assert reloaded._DEFAULTS.changed_only is False  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom/diff_validation_report.json'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_DIFF_VALIDATION_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
