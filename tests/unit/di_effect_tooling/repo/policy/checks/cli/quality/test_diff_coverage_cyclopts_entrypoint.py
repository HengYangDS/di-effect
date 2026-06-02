"""Tests for the diff-coverage check Cyclopts entrypoint."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.policy.checks.cli.quality.diff_coverage as diff_coverage_module

# ============================================================================
# Tests
# ============================================================================


def test_diff_coverage_main_invokes_cyclopts_entrypoint_with_public_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(diff_coverage_module, 'run', fake_run)

    exit_code = diff_coverage_module.main(
        [
            '--coverage-json',
            'var/reports/coverage.json',
            '--base',
            'origin/dev',
            '--head',
            'HEAD',
            '--fail-under',
            '88.5',
            '--show-missing',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].coverage_json == 'var/reports/coverage.json'
    assert captured[0].base == 'origin/dev'
    assert captured[0].head == 'HEAD'
    assert captured[0].fail_under == 88.5
    assert captured[0].show_missing is True
