"""Tests run_policy listing and early module-entrypoint checks."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.policy.cli.run as run_policy_module
import di_effect_tooling.repo.policy.scope.change_flags as policy_change_flags
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.boundaries import (
    build_repo_boundary_check_command,
)
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_run_policy_list_json() -> None:
    from typer.testing import CliRunner

    result = CliRunner().invoke(run_policy_module.app, ['--list', '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['steps']
    labels = {step['label'] for step in payload['steps']}
    assert 'Check ADR code links' in labels
    assert 'Check DEC implementation links' in labels
    assert 'Check decision integrity' in labels


def test_run_policy_list_json_bypasses_implicit_frontloaded_scope_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(
        run_policy_module.policy_changes,
        '_resolve_requested_scope_source',
        lambda _args: 'frontloaded_scope',
    )

    def _unexpected_resolution(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN002, ANN003
        raise AssertionError('list mode should not resolve implicit changed scope')

    monkeypatch.setattr(
        run_policy_module.policy_changes,
        '_resolve_changed',
        _unexpected_resolution,
    )

    result = CliRunner().invoke(run_policy_module.app, ['--list', '--json'])

    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['steps']


def test_policy_steps_include_residue_boundary_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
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
    target = next(step for step in steps if step.get('label') == 'Check residue boundary')
    command = target['command']
    assert command == build_repo_governance_check_command(
        'residue-boundary',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    )


def test_policy_steps_drop_removed_governance_report_sync_surfaces(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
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
    labels = {step.get('label') for step in steps}

    assert 'Export policy registry JSON' not in labels
    assert 'Generate policy appendix' not in labels


def test_policy_steps_disable_reference_labels_when_docs_changed_scope_is_empty(
    tmp_path: Path,
) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/di-effect-tooling/src/di_effect_tooling/example.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'python': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check markdown reference labels']['disabled'] is True


def test_policy_steps_use_public_command_plane_for_scope_bound_checks(tmp_path: Path) -> None:
    readme = tmp_path / 'README.md'
    cli_file = tmp_path / 'packages' / 'di-effect-cli' / 'src' / 'di_effect_cli' / 'doctor.py'
    readme.write_text('# repo\n', encoding='utf-8')
    cli_file.parent.mkdir(parents=True, exist_ok=True)
    cli_file.write_text('def app():\n    return 1\n', encoding='utf-8')
    changed_files = ['README.md', 'packages/di-effect-cli/src/di_effect_cli/doctor.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=changed_files,
        docs_scoped_files=changed_files,
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags=flags,
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check package init boundaries']['command'] == [
        *build_command_plane_tool_command(
            'repo.check.boundaries.package-init',
            python_executable=sys.executable,
        ),
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert by_label['Check private import boundaries'][
        'command'
    ] == build_repo_boundary_check_command(
        'private-imports',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    )
    assert by_label['Check CLI smoke']['command'] == build_command_plane_tool_command(
        'repo.check.cli.smoke',
        '--cache',
        'packages/di-effect-cli',
        python_executable=sys.executable,
    )
    assert by_label['Check CLI help contract']['command'] == build_command_plane_tool_command(
        'repo.check.cli.help-contract',
        python_executable=sys.executable,
    )
    assert by_label['Check CLI completions']['command'] == build_command_plane_tool_command(
        'repo.check.cli.completions',
        'packages/di-effect-cli',
        python_executable=sys.executable,
    )
    assert by_label['Check BOM markers and line endings'][
        'command'
    ] == build_command_plane_tool_command(
        'repo.check.quality.bom',
        'README.md',
        'packages/di-effect-cli/src/di_effect_cli/doctor.py',
        python_executable=sys.executable,
    )
    assert by_label['Check guidelines links']['command'] == build_docs_governance_check_command(
        'guidelines-links',
        'README.md',
    )
