"""Tests for worktree safety Cyclopts entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.policy.checks.cli.worktree.primary_branch as primary_branch_module
import di_effect_tooling.repo.policy.checks.cli.worktree.primary_mutation as primary_mutation_module
import di_effect_tooling.repo.policy.checks.cli.worktree.single_writer as single_writer_module

# ============================================================================
# Tests
# ============================================================================


def test_primary_branch_main_invokes_cyclopts_entrypoint_with_branch_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(primary_branch_module, 'run', fake_run)

    exit_code = primary_branch_module.main(['--repair', '--expected-branch', 'main'])

    assert exit_code == 0
    assert captured
    assert captured[0].repair is True
    assert captured[0].expected_branch == 'main'


def test_primary_mutation_main_invokes_cyclopts_entrypoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(primary_mutation_module, 'run', fake_run)

    exit_code = primary_mutation_module.main([])

    assert exit_code == 0
    assert len(captured) == 1


def test_single_writer_main_invokes_cyclopts_entrypoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(single_writer_module, 'run', fake_run)

    exit_code = single_writer_module.main([])

    assert exit_code == 0
    assert len(captured) == 1
