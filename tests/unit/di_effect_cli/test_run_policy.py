"""Tests for run_policy CLI listing."""

# ============================================================================
# Imports
# ============================================================================

import json

import pytest

from scripts.run import run_policy as run_policy_module

# ============================================================================
# Tests
# ============================================================================


def test_run_policy_list_json():
    from typer.testing import CliRunner

    result = CliRunner().invoke(run_policy_module.app, ['--list', '--json'])
    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload['steps']
    labels = {step['label'] for step in payload['steps']}
    assert 'Check ADR code links' in labels


def test_policy_steps_include_no_shims_check(tmp_path):
    steps = run_policy_module._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check compatibility-marker keywords'
    )
    command = target['command']
    assert 'scripts/checks/check_no_shims_or_deprecated.py' in command
    assert '--changed-only' in command


def test_policy_steps_include_process_lifecycle_audit(tmp_path):
    steps = run_policy_module._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['scripts/maintenance/manage_local_scheduler.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Audit process lifecycle governance'
    )
    command = target['command']
    assert 'scripts/maintenance/audit_process_lifecycle.py' in command
    assert '--strict' in command


def test_policy_steps_include_ty_gate_when_supported(tmp_path):
    if run_policy_module.sys.version_info < (3, 8):
        pytest.skip('ty gate requires Python 3.8+')
    steps = run_policy_module._policy_steps(  # noqa: SLF001
        changed_only=False,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=None,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    labels = {step['label'] for step in steps}
    assert 'Check ty' in labels
