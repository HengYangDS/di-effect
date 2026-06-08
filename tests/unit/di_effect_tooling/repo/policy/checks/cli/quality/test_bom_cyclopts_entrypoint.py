"""Tests for the BOM check Cyclopts entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.quality.bom as bom_module

# ============================================================================
# Tests
# ============================================================================


def test_bom_main_invokes_cyclopts_entrypoint_with_paths_and_targets_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = []
    targets_file = tmp_path / 'bom.txt'

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(bom_module, 'run', fake_run)

    exit_code = bom_module.main(
        [
            'README.md',
            'pyproject.toml',
            '--targets-file',
            str(targets_file),
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].paths == ['README.md', 'pyproject.toml']
    assert captured[0].targets_file == targets_file
