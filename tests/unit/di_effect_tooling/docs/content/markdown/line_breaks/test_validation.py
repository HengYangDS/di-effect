"""Tests for Markdown line-break validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.content.markdown.line_breaks.validation as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_reports_files_that_need_line_break_normalization(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n\n' + ('word ' * 30).strip() + '\n', encoding='utf-8')

    monkeypatch.setattr(module.scan_runtime, 'selected_markdown_paths', lambda _paths: [target])

    code = module.run(TestNamespace(paths=[target]))
    output = capsys.readouterr().out

    assert code == 1
    assert 'Markdown line-break validation' in output
    assert f'{target}: needs line-break normalization' in output
    assert 'Run di-effect docs normalize markdown line-breaks on the reported paths.' in output


def test_run_passes_when_selected_files_are_normalized(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n\nShort line.\n', encoding='utf-8')

    monkeypatch.setattr(module.scan_runtime, 'selected_markdown_paths', lambda _paths: [target])

    code = module.run(TestNamespace(paths=[target]))
    output = capsys.readouterr().out

    assert code == 0
    assert output == ''
    assert 'Markdown line-break validation passed.' in caplog.text
    assert 'needs line-break normalization' not in output
