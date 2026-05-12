"""Tests for `di_effect_tooling.repo.policy.catalog.step_builder.python`."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.catalog.step_builder.commands as step_commands
import di_effect_tooling.repo.policy.catalog.step_builder.python as module
import di_effect_tooling.repo.policy.scope.targets as policy_targets
import di_effect_tooling.repo.policy.scope.text_targets as policy_text_targets
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.portability import (
    build_repo_portability_check_command,
)
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_should_inline_targets_rejects_large_argument_vectors() -> None:
    targets = ['packages/' + ('x' * 1000) + '.py' for _ in range(7)]

    assert policy_text_targets.should_inline_targets(targets) is False


def test_build_py36_step_writes_targets_file_when_targets_are_too_long(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = capture_emit_lines(monkeypatch, step_commands)
    monkeypatch.setattr(
        policy_targets,
        '_collect_py36_targets',
        lambda _root, _changed_files: (
            ['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'] * 250
        ),
    )
    monkeypatch.setattr(policy_text_targets, 'should_inline_targets', lambda _targets: False)

    step = module._build_py36_step(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        changed_files=['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'],
        base='origin/main',
        head='HEAD',
    )

    assert step is not None
    expected_prefix = build_repo_portability_check_command(
        'py36',
        '--targets-file',
    )
    assert step['command'][: len(expected_prefix)] == expected_prefix
    assert step['command'][len(expected_prefix)].startswith('var/cache/policy/scoped_targets/')
    assert any('Python 3.6 compatibility targets too long' in line for line in emitted)


def test_append_mypy_step_writes_targets_file_when_targets_are_too_long(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    steps = []
    emitted = capture_emit_lines(monkeypatch, step_commands)
    monkeypatch.setattr(
        policy_targets,
        '_collect_changed_package_python_targets',
        lambda _root, _changed_files: ['packages/demo/src/demo.py'] * 250,
    )
    monkeypatch.setattr(policy_text_targets, 'should_inline_targets', lambda _targets: False)

    module._append_mypy_step(  # noqa: SLF001
        steps,
        root=tmp_path,
        changed_files=['packages/demo/src/demo.py'],
        mypy_changed_only=True,
    )

    assert len(steps) == 1
    expected_prefix = build_command_plane_tool_command(
        'repo.check.quality.mypy',
        '--no-daemon',
        '--targets-file',
        python_executable=module.sys.executable,
    )
    assert expected_prefix is not None
    assert steps[0]['command'][: len(expected_prefix)] == expected_prefix
    assert steps[0]['command'][len(expected_prefix)].startswith('var/cache/policy/scoped_targets/')
    assert any('mypy targets too long' in line for line in emitted)


def test_python_policy_steps_skip_docstring_gates_when_collectors_have_no_targets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pydoclint_steps = []
    docstr_steps = []
    import_style_steps = []
    public_import_steps = []
    ty_steps = []

    monkeypatch.setattr(
        policy_targets,
        '_collect_pydoclint_targets',
        lambda _root, _changed_files: [],
    )
    monkeypatch.setattr(
        policy_targets,
        '_collect_docstr_targets',
        lambda _root, _changed_files: [],
    )
    monkeypatch.setattr(
        policy_targets,
        '_collect_import_style_targets',
        lambda _root, _changed_files: ['docs/guide.md'],
    )
    monkeypatch.setattr(
        policy_targets,
        '_collect_public_import_contract_targets',
        lambda _changed_files: ['docs/guide.md'],
    )
    monkeypatch.setattr(
        policy_targets,
        '_collect_changed_package_python_targets',
        lambda _root, _changed_files: ['packages/demo/src/demo.py'],
    )
    monkeypatch.setattr(
        policy_targets,
        '_requires_full_import_style_scan',
        lambda _changed_files: False,
    )
    monkeypatch.setattr(
        policy_targets,
        '_requires_full_public_import_contracts_scan',
        lambda _changed_files: False,
    )

    module._append_pydoclint_step(  # noqa: SLF001
        pydoclint_steps,
        root=tmp_path,
        changed_only=True,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py'
        ],
    )
    module._append_docstr_coverage_step(  # noqa: SLF001
        docstr_steps,
        root=tmp_path,
        changed_only=True,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py'
        ],
    )
    module._append_import_style_step(  # noqa: SLF001
        import_style_steps,
        root=tmp_path,
        changed_only=True,
        changed_files=['docs/guide.md'],
    )
    module._append_public_import_contracts_step(  # noqa: SLF001
        public_import_steps,
        root=tmp_path,
        changed_only=True,
        changed_files=['docs/guide.md'],
    )
    module._append_ty_step(  # noqa: SLF001
        ty_steps,
        root=tmp_path,
        changed_files=['packages/demo/src/demo.py'],
        ty_changed_only=True,
    )

    assert pydoclint_steps == []
    assert docstr_steps == []
    assert import_style_steps[0]['command'] == build_command_plane_tool_command(
        'repo.check.imports.style',
        'docs/guide.md',
        python_executable=sys.executable,
    )
    assert public_import_steps[0]['command'] == build_command_plane_tool_command(
        'repo.check.imports.public',
        'docs/guide.md',
        python_executable=sys.executable,
    )
    if sys.version_info < (3, 8):
        assert ty_steps == []
    else:
        assert ty_steps[0]['command'] == build_command_plane_tool_command(
            'repo.check.quality.ty',
            'packages/demo/src/demo.py',
            python_executable=sys.executable,
        )
        assert ty_steps[0]['step_id'] == 'python.ty'


def test_docstring_scope_collectors_split_signature_and_coverage_targets(tmp_path: Path) -> None:
    tool_path = tmp_path / 'tools' / 'demo.py'
    package_path = tmp_path / 'packages' / 'demo' / 'src' / 'demo.py'
    tool_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.parent.mkdir(parents=True, exist_ok=True)
    tool_path.write_text('VALUE = 1\n', encoding='utf-8')
    package_path.write_text('VALUE = 2\n', encoding='utf-8')

    changed_files = [
        'tools/demo.py',
        'packages/demo/src/demo.py',
    ]

    assert policy_targets._collect_pydoclint_targets(tmp_path, changed_files) == changed_files
    assert policy_targets._collect_docstr_targets(tmp_path, changed_files) == [
        'packages/demo/src/demo.py'
    ]
