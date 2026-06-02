"""Tests for the portability-import check Cyclopts entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.imports.portability as portability_module

# ============================================================================
# Tests
# ============================================================================


def test_portability_imports_main_invokes_cyclopts_entrypoint_with_paths_and_targets_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(portability_module, 'run', fake_run)

    exit_code = portability_module.main(
        [
            'packages/demo/src/demo/safe.py',
            'tests/unit/demo/test_safe.py',
            '--targets-file',
            'var/cache/policy/scoped_targets/portability-imports.txt',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].paths == [
        Path('packages/demo/src/demo/safe.py'),
        Path('tests/unit/demo/test_safe.py'),
    ]
    assert captured[0].targets_file == Path(
        'var/cache/policy/scoped_targets/portability-imports.txt'
    )
