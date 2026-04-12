"""Tests for run_policy module-dependency contract scoping."""

# ============================================================================
# Imports
# ============================================================================

import sys

import di_effect_tooling.repo.policy.change_flags as policy_change_flags
import di_effect_tooling.repo.policy.shared as policy_shared
from scripts.run import run_policy

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_scope_module_dependency_contracts_to_changed_package_python(tmp_path):
    package_path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'demo.py'
    )
    package_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.write_text('from di_effect_tooling.repo import policy_loader\n', encoding='utf-8')
    changed_files = ['packages/di-effect-tooling/src/di_effect_tooling/repo/demo.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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
    module_dependency_step = {step['label']: step for step in steps}[
        'Check module dependency contracts'
    ]

    assert module_dependency_step['command'] == [
        sys.executable,
        'scripts/checks/check_module_dependency_contracts.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/demo.py',
    ]
    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            module_dependency_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_keep_full_scope_for_policy_sensitive_module_dependency_changes(tmp_path):
    package_path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'demo.py'
    )
    package_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.write_text('from di_effect_tooling.repo import policy_loader\n', encoding='utf-8')
    changed_files = [
        '.config/tooling/repo/module_dependency_contracts.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/demo.py',
    ]
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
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

    assert {step['label']: step for step in steps}['Check module dependency contracts'][
        'command'
    ] == [
        sys.executable,
        'scripts/checks/check_module_dependency_contracts.py',
    ]
