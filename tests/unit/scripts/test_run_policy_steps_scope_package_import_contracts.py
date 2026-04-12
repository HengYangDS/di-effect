"""Tests for run_policy package-import contract scoping."""

# ============================================================================
# Imports
# ============================================================================

import sys

import di_effect_tooling.repo.policy.change_flags as policy_change_flags
from scripts.run import run_policy

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_scope_package_import_contracts_to_changed_package_python(tmp_path):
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
    package_path.write_text('import di_effect_core\n', encoding='utf-8')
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

    assert {step['label']: step for step in steps}['Check package import contracts']['command'] == [
        sys.executable,
        'scripts/checks/check_package_import_contracts.py',
        'packages/di-effect-tooling',
    ]


def test_policy_steps_keep_full_scope_for_policy_sensitive_package_import_changes(tmp_path):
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
    package_path.write_text('import di_effect_core\n', encoding='utf-8')
    changed_files = [
        '.config/tooling/repo/assembly_dependency_contracts.toml',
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

    assert {step['label']: step for step in steps}['Check package import contracts']['command'] == [
        sys.executable,
        'scripts/checks/check_package_import_contracts.py',
    ]
