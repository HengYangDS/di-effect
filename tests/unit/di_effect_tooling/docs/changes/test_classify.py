"""Tests for di_effect_tooling.docs.changes.classify."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.changes.classify as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_normalize_text_rejects_utf8_bom() -> None:
    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        module._normalize_text('\ufeff# Title')  # noqa: SLF001


def test_git_output_uses_strict_utf8(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = []

    def _run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls.append((command, kwargs))
        return command_result(stdout='docs/demo.md\n')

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


def test_git_show_text_uses_strict_utf8(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = []

    def _run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls.append((command, kwargs))
        return command_result(stdout='body\n')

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
