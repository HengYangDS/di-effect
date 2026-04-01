"""Tests for scoped script private-access policy wiring in run_policy."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_policy

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_scope_script_private_access_to_changed_python(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('from scripts.shared._internal import value\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    private_access_step = {step['label']: step for step in steps}['Check script private-access']

    assert private_access_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_script_private_access.py',
        'scripts/run/demo.py',
    ]
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            private_access_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_scope_script_private_access_when_checker_changes(tmp_path):
    checker_path = tmp_path / 'scripts' / 'checks' / 'check_script_private_access.py'
    checker_path.parent.mkdir(parents=True, exist_ok=True)
    checker_path.write_text('from pathlib import Path\n', encoding='utf-8')
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('from scripts.shared._internal import value\n', encoding='utf-8')
    changed_files = [
        'scripts/checks/check_script_private_access.py',
        'scripts/run/demo.py',
    ]
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    private_access_step = {step['label']: step for step in steps}['Check script private-access']

    assert private_access_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_script_private_access.py',
        'scripts/checks/check_script_private_access.py',
        'scripts/run/demo.py',
    ]
