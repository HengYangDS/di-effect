"""Tests for repo Python subprocess env boundary helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.execution.boundary as boundary_module
import di_effect_tooling.repo.policy.checks.surfaces.execution.repo_python_subprocess_env as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / 'repo_path_bootstrap.py').is_file():
            return parent
    raise RuntimeError('Unable to locate repo root for real-file regression test.')


# ============================================================================
# Tests
# ============================================================================


def test_collect_repo_python_subprocess_env_issues_flags_run_command_without_env(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'

    write_text_fixture(
        source,
        'import sys\n'
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        "COMMAND_SUFFIX = ('-m', 'di_effect_tooling.repo.demo.cli.control', '--check')\n"
        '\n'
        'def run(root):\n'
        '    command = [sys.executable, *COMMAND_SUFFIX]\n'
        '    return run_command(command, cwd=root, check=False)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py:8: '
        'repo Python module subprocess "di_effect_tooling.repo.demo.cli.control" via '
        'run_command has no explicit env=...; pass env=apply_pythonpath(root=...) or an '
        'explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_flags_builder_commands_without_env(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'

    write_text_fixture(
        source,
        'from di_effect_tooling.process.commands.argv import build_module_command\n'
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        'def run(root):\n'
        "    command = build_module_command('di_effect_tooling.repo.commands.checks.demo')\n"
        '    return run_command(command, cwd=root, capture_output=True)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py:6: '
        'repo Python module subprocess "di_effect_tooling.repo.commands.checks.demo" via run_command has no explicit '
        'env=...; pass env=apply_pythonpath(root=...) or an explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_accepts_explicit_env(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'

    write_text_fixture(
        source,
        'import sys\n'
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        'def run(root, env):\n'
        "    command = [sys.executable, '-m', 'di_effect_tooling.repo.demo.cli.control']\n"
        '    return run_command(command, cwd=root, env=env, check=False)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == []


def test_collect_repo_python_subprocess_env_issues_flags_non_bootstrapped_env_mapping(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'

    write_text_fixture(
        source,
        'import os\n'
        'import sys\n'
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        'def run(root):\n'
        '    env = dict(os.environ)\n'
        "    command = [sys.executable, '-m', 'di_effect_tooling.repo.demo.cli.control']\n"
        '    return run_command(command, cwd=root, env=env, check=False)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py:8: '
        'repo Python module subprocess "di_effect_tooling.repo.demo.cli.control" via '
        'run_command uses non-bootstrapped env=env=dict(os.environ); pass '
        'env=apply_pythonpath(root=...) or an explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_flags_subprocess_run_without_env(
    tmp_path: Path,
) -> None:
    source = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
    )

    write_text_fixture(
        source,
        'import subprocess\n'
        'import sys\n'
        '\n'
        'def run(root):\n'
        "    command = [sys.executable, '-m', 'di_effect_tooling.repo.commands.checks.demo']\n"
        '    return subprocess.run(command, cwd=root, check=False)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py:6: repo Python module subprocess "di_effect_tooling.repo.commands.checks.demo" via '
        'subprocess.run has no explicit env=...; pass env=apply_pythonpath(root=...) or an '
        'explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_flags_subprocess_call_without_env(
    tmp_path: Path,
) -> None:
    source = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
    )

    write_text_fixture(
        source,
        'import subprocess\n'
        'import sys\n'
        '\n'
        'def run(root):\n'
        "    command = [sys.executable, '-m', 'di_effect_tooling.repo.commands.checks.demo']\n"
        '    return subprocess.call(command, cwd=root)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py:6: repo Python module subprocess "di_effect_tooling.repo.commands.checks.demo" via '
        'subprocess.call has no explicit env=...; pass env=apply_pythonpath(root=...) or an '
        'explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_flags_starred_tail_repo_module_commands(
    tmp_path: Path,
) -> None:
    source = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
    )

    write_text_fixture(
        source,
        'import os\n'
        'import subprocess\n'
        '\n'
        'def run(root, python_executable, tokens):\n'
        '    env = dict(os.environ)\n'
        "    command = [python_executable, '-m', 'di_effect_tooling.repo.commands.checks.demo', *tokens]\n"
        '    return subprocess.run(command, cwd=root, check=False, env=env)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py:7: repo Python module subprocess "di_effect_tooling.repo.commands.checks.demo" via '
        'subprocess.run uses non-bootstrapped env=env=dict(os.environ); pass '
        'env=apply_pythonpath(root=...) or an explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_ignores_docker_exec_repo_module_commands(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/openspec/runtime/demo.py'

    write_text_fixture(
        source,
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        'def run(root, compose_base_args, service):\n'
        '    command = [\n'
        '        *compose_base_args,\n'
        "        'exec',\n"
        "        '-T',\n"
        '        service,\n'
        "        'python',\n"
        "        '-m',\n"
        "        'di_effect_tooling.mcp',\n"
        "        'smoke',\n"
        '    ]\n'
        '    return run_command(command, cwd=root, check=False)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == []


def test_collect_repo_python_subprocess_env_issues_scans_extensionless_githook_entrypoints(
    tmp_path: Path,
) -> None:
    source = tmp_path / '.githooks' / 'pre-commit'

    write_text_fixture(
        source,
        '#!/usr/bin/env python\n'
        'import sys\n'
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        'def main(root):\n'
        "    command = [sys.executable, '-m', 'di_effect_tooling.repo.control_plane.checks.guidance.skill_activation']\n"
        '    return run_command(command, cwd=root)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == [
        '.githooks/pre-commit:7: repo Python module subprocess '
        '"di_effect_tooling.repo.control_plane.checks.guidance.skill_activation" via run_command has no explicit '
        'env=...; pass env=apply_pythonpath(root=...) or an explicit equivalent'
    ]


def test_collect_repo_python_subprocess_env_issues_ignores_non_python_githook_entrypoints(
    tmp_path: Path,
) -> None:
    source = tmp_path / '.githooks' / 'pre-commit'

    write_text_fixture(
        source,
        'import sys\n'
        'from di_effect_tooling.process.commands.execution.run import run_command\n'
        '\n'
        'def main(root):\n'
        "    command = [sys.executable, '-m', 'di_effect_tooling.repo.control_plane.checks.guidance.skill_activation']\n"
        '    return run_command(command, cwd=root)\n',
    )

    assert module.collect_repo_python_subprocess_env_issues(tmp_path) == []


def test_collect_execution_boundary_issues_includes_repo_python_subprocess_env_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(boundary_module, 'collect_justfile_boundary_issues', lambda root: [])
    monkeypatch.setattr(boundary_module, 'collect_hook_boundary_issues', lambda root: [])
    monkeypatch.setattr(boundary_module, 'collect_ci_pipeline_boundary_issues', lambda root: [])
    monkeypatch.setattr(boundary_module, 'collect_collaboration_profile_issues', lambda root: [])
    monkeypatch.setattr(
        boundary_module,
        'collect_repo_python_subprocess_env_issues',
        lambda root: ['repo-python-env issue'],
    )
    monkeypatch.setattr(
        boundary_module, 'collect_module_execution_entrypoint_issues', lambda root: []
    )

    assert boundary_module.collect_execution_boundary_issues(tmp_path) == ['repo-python-env issue']


def test_repo_has_no_repo_python_subprocesses_without_explicit_env() -> None:
    assert module.collect_repo_python_subprocess_env_issues(_repo_root()) == []
