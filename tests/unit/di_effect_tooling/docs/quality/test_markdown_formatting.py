"""Tests for canonical Markdown formatting command behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.docs.quality.markdown.formatting as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_markdown_formatting_check_uses_strict_mdformat_runtime(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = write_text_fixture(tmp_path / 'docs' / 'guide.md', '# Guide\n')
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.markdown_check_cache, 'cache_spec_for_key', lambda _key: None)
    monkeypatch.setattr(
        module,
        'run_strict_mdformat_check',
        lambda **kwargs: calls.append(kwargs) or 0,
    )

    code = module._run_markdown_conventions_scan(  # noqa: SLF001
        SimpleNamespace(
            paths=[Path('docs/guide.md')],
            check=True,
            include_ssot=False,
            cache=False,
            cache_path=None,
            path_glob_matcher=module.matches_any_path_glob,
        )
    )

    assert code == 0
    assert calls == [
        {
            'root': tmp_path,
            'config': str(module.QUALITY_STRICT_MDFORMAT_CONFIG),
            'files': (target.as_posix(),),
        }
    ]


def test_markdown_formatting_include_ssot_default_scans_live_openspec_specs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    doc = write_text_fixture(tmp_path / 'docs' / 'guide.md', '# Guide\n')
    spec = write_text_fixture(
        tmp_path / 'openspec' / 'specs' / 'runtime-readiness' / 'spec.md',
        '# Runtime Readiness\n',
    )
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.markdown_check_cache, 'cache_spec_for_key', lambda _key: None)
    monkeypatch.setattr(
        module,
        'run_strict_mdformat_check',
        lambda **kwargs: calls.append(kwargs) or 0,
    )

    code = module._run_markdown_conventions_scan(  # noqa: SLF001
        SimpleNamespace(
            paths=[],
            check=True,
            include_ssot=True,
            cache=False,
            cache_path=None,
            path_glob_matcher=module.matches_any_path_glob,
        )
    )

    assert code == 0
    assert len(calls) == 1
    assert set(calls[0]['files']) == {doc.as_posix(), spec.as_posix()}


def test_markdown_formatting_apply_uses_strict_mdformat_runtime(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = write_text_fixture(tmp_path / 'docs' / 'guide.md', '# Guide\n')
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'apply_strict_mdformat',
        lambda **kwargs: calls.append(kwargs) or 0,
    )

    code = module._run_markdown_conventions_scan(  # noqa: SLF001
        SimpleNamespace(
            paths=[Path('docs/guide.md')],
            check=False,
            include_ssot=False,
            cache=False,
            cache_path=None,
            path_glob_matcher=module.matches_any_path_glob,
        )
    )

    assert code == 0
    assert calls == [
        {
            'root': tmp_path,
            'config': str(module.QUALITY_STRICT_MDFORMAT_CONFIG),
            'files': (target.as_posix(),),
        }
    ]
