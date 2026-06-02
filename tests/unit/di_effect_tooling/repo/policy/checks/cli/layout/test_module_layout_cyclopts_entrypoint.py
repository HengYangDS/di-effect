"""Tests for the module-layout check Cyclopts entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.module_layout as module_layout_module

# ============================================================================
# Tests
# ============================================================================


def test_module_layout_main_invokes_cyclopts_entrypoint_with_paths_scope_and_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module_layout_module, 'run', fake_run)

    exit_code = module_layout_module.main(
        [
            'packages/demo/src/demo/safe.py',
            'tests/unit/demo/test_safe.py',
            '--changed-only',
            '--base',
            'origin/dev',
            '--head',
            'HEAD',
            '--no-cache',
            '--cache-path',
            'var/cache/module_layout.json',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].paths == (
        Path('packages/demo/src/demo/safe.py'),
        Path('tests/unit/demo/test_safe.py'),
    )
    assert captured[0].changed_only is True
    assert captured[0].base == 'origin/dev'
    assert captured[0].head == 'HEAD'
    assert captured[0].cache is False
    assert captured[0].cache_path == 'var/cache/module_layout.json'
