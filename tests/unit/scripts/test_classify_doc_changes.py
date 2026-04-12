"""Tests for scripts.maintenance.classify_doc_changes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.maintenance import classify_doc_changes as module

# ============================================================================
# Tests
# ============================================================================


def test_normalize_text_rejects_utf8_bom():
    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        module._normalize_text('\ufeff# Title')  # noqa: SLF001


def test_git_output_uses_strict_utf8(monkeypatch, tmp_path: Path):
    calls = []

    def _run_command(command, **kwargs):  # noqa: ANN001
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout='docs/demo.md\n', stderr='')

    monkeypatch.setattr(module, 'run_command', _run_command)

    assert module._git_output(tmp_path, ['git', 'diff', '--name-only']) == ['docs/demo.md']  # noqa: SLF001
    assert calls == [
        (
            ['git', 'diff', '--name-only'],
            {
                'cwd': tmp_path,
                'capture_output': True,
                'text': True,
                'encoding': 'utf-8',
            },
        )
    ]


def test_git_show_text_uses_strict_utf8(monkeypatch, tmp_path: Path):
    calls = []

    def _run_command(command, **kwargs):  # noqa: ANN001
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout='body\n', stderr='')

    monkeypatch.setattr(module, 'run_command', _run_command)

    assert module._git_show_text(tmp_path, 'HEAD', Path('docs/demo.md')) == 'body\n'  # noqa: SLF001
    assert calls == [
        (
            ['git', 'show', 'HEAD:docs/demo.md'],
            {
                'cwd': tmp_path,
                'capture_output': True,
                'text': True,
                'encoding': 'utf-8',
            },
        )
    ]
