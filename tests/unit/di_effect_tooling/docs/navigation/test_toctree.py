"""Tests for di_effect_tooling.docs.navigation.toctree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.navigation.toctree as toctree

# ============================================================================
# Tests
# ============================================================================


def test_iter_docs_skips_generated_and_index(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    docs_root = tmp_path / 'docs'
    (docs_root / 'guides').mkdir(parents=True)
    (docs_root / 'api' / '_autosummary').mkdir(parents=True)
    (docs_root / '_generated').mkdir(parents=True)
    (docs_root / '_meta').mkdir(parents=True)
    (docs_root / 'index.rst').write_text('root\n', encoding='utf-8')
    (docs_root / 'guides' / 'intro.md').write_text('# Intro\n', encoding='utf-8')
    (docs_root / 'api' / '_autosummary' / 'stale.rst').write_text('ignore\n', encoding='utf-8')
    (docs_root / '_generated' / 'ignore.rst').write_text('ignore\n', encoding='utf-8')
    (docs_root / '_meta' / 'health-report.md').write_text('# Health\n', encoding='utf-8')
    monkeypatch.setattr(toctree, 'ROOT', tmp_path)
    monkeypatch.setattr(toctree, 'DOCS_ROOT', docs_root)

    assert toctree._iter_docs() == ['guides/intro']  # noqa: SLF001


def test_resolve_output_path_uses_repo_root_for_relative_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(toctree, 'ROOT', tmp_path)

    assert toctree._resolve_output_path('var/out.rst') == tmp_path / 'var' / 'out.rst'  # noqa: SLF001


def test_check_toctree_returns_zero_when_content_matches(tmp_path: Path) -> None:
    path = tmp_path / 'all_docs.rst'
    content = 'All Docs\n========\n'
    path.write_text(content, encoding='utf-8')

    assert toctree._check_toctree(path, content) == 0  # noqa: SLF001


def test_run_writes_toctree_via_shared_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output_path = tmp_path / 'docs' / '_generated' / 'all_docs.rst'

    monkeypatch.setattr(toctree, '_iter_docs', lambda: ['guides/intro'])
    monkeypatch.setattr(toctree, '_resolve_output_path', lambda _raw: output_path)

    assert toctree._run(type('Args', (), {'output_path': None, 'check': False})()) == 0  # noqa: SLF001
    assert output_path.read_text(encoding='utf-8') == (
        'All Docs\n========\n\n.. toctree::\n   :maxdepth: 1\n\n   ../guides/intro\n'
    )
    assert capsys.readouterr().out.splitlines() == [f'Generated {output_path} with 1 entries']
