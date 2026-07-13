"""Tests for task-branch Git runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess

import di_effect_tooling.repo.task_branch.lifecycle.runtime as module

# ============================================================================
# Tests
# ============================================================================


def test_run_git_disables_signing_only_for_internal_hook_isolated_mutations(
    tmp_path: Path,
) -> None:
    (tmp_path / '.git').mkdir()
    commands: list[list[str]] = []

    def _run_command(
        command: list[str],
        *,
        cwd: Path,
        capture_output: bool,
        encoding: str,
    ) -> CompletedProcess:
        assert cwd == tmp_path
        assert capture_output is True
        assert encoding == 'utf-8'
        commands.append(command)
        return CompletedProcess(args=command, returncode=0)

    module.run_git(
        tmp_path,
        ['status', '--short'],
        capture_output=True,
        run_command_fn=_run_command,
    )
    module.run_git(
        tmp_path,
        ['cherry-pick', 'abc123'],
        capture_output=True,
        run_command_fn=_run_command,
        disable_hooks=True,
    )

    assert commands[0] == ['git', 'status', '--short']
    assert commands[1][:4] == ['git', '-c', 'commit.gpgsign=false', '-c']
    assert commands[1][4].startswith('core.hooksPath=')
    assert commands[1][5:] == ['cherry-pick', 'abc123']
