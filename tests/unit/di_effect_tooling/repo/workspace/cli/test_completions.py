"""Tests for workspace completion artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.workspace.cli.completions as module

# ============================================================================
# Tests
# ============================================================================


def test_generation_defaults_to_bash_and_prunes_stale_outputs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    stale = tmp_path / 'var' / 'artifacts' / 'completions' / 'zsh' / 'di-effect.zsh'
    stale.parent.mkdir(parents=True)
    stale.write_text('stale\n', encoding='utf-8')

    exit_code = module._run_generation(  # noqa: SLF001
        output_dir='var/artifacts/completions',
        shells=None,
        check=False,
        paths=[],
    )

    assert exit_code == 0
    bash = tmp_path / 'var' / 'artifacts' / 'completions' / 'bash' / 'di-effect.bash'
    assert '_DI_EFFECT_COMPLETE=complete_bash' in bash.read_text(encoding='utf-8')
    assert not stale.exists()


def test_check_fails_for_stale_completion_outputs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    stale = tmp_path / 'var' / 'artifacts' / 'completions' / 'fish' / 'di-effect.fish'
    stale.parent.mkdir(parents=True)
    stale.write_text('stale\n', encoding='utf-8')

    exit_code = module._run_generation(  # noqa: SLF001
        output_dir='var/artifacts/completions',
        shells=['bash'],
        check=True,
        paths=[],
    )

    assert exit_code == 1
