"""Tests for the pyreverse architecture runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.runtime.pyreverse as module

# ============================================================================
# Tests
# ============================================================================


def test_run_pyreverse_builds_and_executes_canonical_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: 'pyreverse')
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
            or 9
        ),
    )

    result = module.run_pyreverse(
        root=tmp_path,
        packages=['di_effect_core'],
        output_dir=tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyreverse',
        project='di-effect',
        output_format='mmd',
    )

    assert result == (9, tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyreverse')
    assert captured == {
        'label': 'Running pyreverse',
        'command': [
            'pyreverse',
            '-o',
            'mmd',
            '-p',
            'di-effect',
            '-d',
            str(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyreverse'),
            'di_effect_core',
        ],
        'cwd': tmp_path,
        'env': {'PYTHONPATH': 'configured'},
    }
