"""Tests for artifact cleanup safety boundaries."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.artifacts.cleanup as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_split_skips_preserved_var_paths(tmp_path: Path) -> None:
    paths = [
        tmp_path / 'var' / 'artifacts' / 'completions',
        tmp_path / 'var' / 'artifacts' / 'repo',
        tmp_path / 'var' / 'cache',
        tmp_path / 'var' / 'system',
        tmp_path / 'var' / 'tools',
        tmp_path / 'var' / 'tools' / 'mcp',
    ]

    cleanable, preserve_first = module._split_preserve_first_targets(  # noqa: SLF001
        tmp_path,
        paths,
    )

    assert [path.relative_to(tmp_path).as_posix() for path in cleanable] == ['var/cache']
    assert preserve_first == []


def test_include_var_dry_run_keeps_preserved_var_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / 'var' / 'artifacts' / 'completions' / 'bash').mkdir(parents=True)
    (tmp_path / 'var' / 'artifacts' / 'completions' / 'bash' / 'di-effect.bash').write_text(
        'complete\n',
        encoding='utf-8',
    )
    (tmp_path / 'var' / 'artifacts' / 'repo').mkdir(parents=True)
    (tmp_path / 'var' / 'cache').mkdir(parents=True)
    (tmp_path / 'var' / 'tools' / 'control_plane').mkdir(parents=True)
    (tmp_path / 'var' / 'tools' / 'mcp').mkdir(parents=True)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(apply=False, include_var=True, include_tools=False)
    )

    assert exit_code == 0
    assert 'Dry-run (use --apply to remove):' in messages
    rendered = '\n'.join(messages)
    assert '- var/cache' in rendered
    assert 'var/artifacts/repo' not in rendered
    assert 'var/artifacts/completions' not in rendered
    assert 'var/tools/control_plane' not in rendered
    assert 'var/tools/mcp' not in rendered


def test_include_var_dry_run_preserves_active_pytest_tmp_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Dry-run target selection must not list active pytest temp roots."""
    active_run = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-active'
    active_run.mkdir(parents=True)
    (active_run / 'worker.tmp').write_text('', encoding='utf-8')
    (tmp_path / 'var' / 'tmp' / 'scratch').mkdir(parents=True)
    (tmp_path / 'var' / 'tmp' / 'scratch' / 'log.txt').write_text('', encoding='utf-8')
    (tmp_path / 'var' / 'cache').mkdir(parents=True)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(apply=False, include_var=True, include_tools=False)
    )

    assert exit_code == 0
    rendered = '\n'.join(messages)
    assert '- var/cache' in rendered
    assert '- var/tmp/scratch' in rendered
    assert '- var/tmp\n' not in f'{rendered}\n'
    assert 'var/tmp/pytest' not in rendered
