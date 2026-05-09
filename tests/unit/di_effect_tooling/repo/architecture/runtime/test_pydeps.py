"""Tests for the pydeps architecture runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.runtime.pydeps as module

# ============================================================================
# Tests
# ============================================================================


def test_run_pydeps_builds_and_executes_canonical_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: 'pydeps')
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'configured'})
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd, env: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                    'env': env,
                }
            )
            or 5
        ),
    )

    result = module.run_pydeps(
        root=tmp_path,
        targets=['packages/di-effect-core/src'],
        dot_output=tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'graph.dot',
        no_output=True,
        no_show=True,
        pylib=True,
        max_bacon=2,
        max_module_depth=3,
    )

    assert result == (5, tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'graph.dot')
    assert captured == {
        'label': 'Running pydeps',
        'command': [
            'pydeps',
            'packages/di-effect-core/src',
            '--dot-output',
            str(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'graph.dot'),
            '--no-output',
            '--no-show',
            '--pylib',
            '--max-bacon',
            '2',
            '--max-module-depth',
            '3',
        ],
        'cwd': tmp_path,
        'env': {'PYTHONPATH': 'configured'},
    }
