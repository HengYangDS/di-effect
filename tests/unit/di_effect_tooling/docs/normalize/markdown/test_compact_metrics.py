"""Tests for di_effect_tooling.docs.normalize.markdown.compact_metrics."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.normalize.markdown.compact_metrics as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_normalize_lines_splits_compact_metrics() -> None:
    lines = [
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
        '',
    ]
    normalized, changed, rewrites = module._normalize_lines(  # noqa: SLF001
        lines,
        min_labels=3,
    )
    assert changed is True
    assert rewrites == 1
    assert normalized[:3] == [
        '- **Total Examples**: 39',
        '- **Test Coverage**: 100%',
        '- **Quality**: Production',
    ]


def test_normalize_lines_skips_fenced_blocks() -> None:
    lines = [
        '```mermaid',
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
        '```',
    ]
    normalized, changed, rewrites = module._normalize_lines(  # noqa: SLF001
        lines,
        min_labels=3,
    )
    assert changed is False
    assert rewrites == 0
    assert normalized == lines


def test_run_writes_normalized_compact_metrics_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '**Total Examples**: 39 **Test Coverage**: 100% **Quality**: Production',
    ]
    target.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    expected_lines, _, _ = module._normalize_lines(lines, min_labels=3)  # noqa: SLF001
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda _root, **_kwargs: [target])

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            check=False,
            min_labels=3,
            paths=[target],
        )
    )

    assert code == 0
    assert captured == {
        'path': target,
        'content': '\n'.join(expected_lines).rstrip('\n') + '\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }
