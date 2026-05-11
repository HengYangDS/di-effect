"""Tests for strict mdformat mode."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.strict.modes.mdformat as module
import di_effect_tooling.docs.runtime.mdformat as runtime_mdformat
from di_effect_tooling.docs.normalize.markdown.line_breaks import LINE_LENGTH_LIMIT
from tests._factories import capture_write_text_path
from tests._toml import write_toml_text_file
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_strict_mdformat_uses_shared_strict_formatter(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'guide.md'
    target.write_text('# Guide\n\nshort\n', encoding='utf-8')
    config = tmp_path / 'mdformat.toml'
    write_toml_text_file(config, 'wrap = 88\n')
    captured = {}

    def _fake_format_strict_markdown(*_args: object, **_kwargs: object) -> object:  # noqa: ANN001
        return '# Guide\n\n' + ('word ' * 30).strip() + '\n'

    monkeypatch.setattr(module, 'format_strict_markdown', _fake_format_strict_markdown)
    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module.apply_strict_mdformat(
        root=tmp_path,
        config=str(config),
        files=['guide.md'],
    )

    assert code == 0
    assert captured['path'] == target
    assert captured['kwargs'] == {'encoding': 'utf-8', 'newline': '\n'}
    assert captured['content'].startswith('# Guide\n\nword word')


def test_format_strict_markdown_applies_line_break_normalization(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'guide.md'

    def _fake_format_markdown(*_args: object, **_kwargs: object) -> object:  # noqa: ANN001
        return '# Guide\n\n' + ('word ' * 30).strip() + '\n'

    monkeypatch.setattr(runtime_mdformat, 'format_markdown', _fake_format_markdown)

    content = runtime_mdformat.format_strict_markdown(
        target,
        '# Guide\n\nshort\n',
        config_dir=tmp_path,
    )

    assert all(len(line) <= LINE_LENGTH_LIMIT for line in content.splitlines())
