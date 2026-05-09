"""Tests for di_effect_tooling.docs.normalize.mermaid.long_labels."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.normalize.mermaid.long_labels as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_normalize_lines_wraps_long_mermaid_labels() -> None:
    lines = [
        '```mermaid',
        'flowchart LR',
        'A["This is a very very long mermaid label"] --> B["ok"]',
        '```',
    ]
    normalized, changed, rewrites = module._normalize_lines(  # noqa: SLF001
        lines,
        max_segment_len=12,
    )
    assert changed is True
    assert rewrites == 1
    assert '<br/>' in normalized[2]


def test_normalize_lines_skips_non_mermaid_content() -> None:
    lines = [
        'A["This is a very very long mermaid label"]',
    ]
    normalized, changed, rewrites = module._normalize_lines(  # noqa: SLF001
        lines,
        max_segment_len=12,
    )
    assert normalized == lines
    assert changed is False
    assert rewrites == 0


def test_normalize_label_text_keeps_urls() -> None:
    value = 'https://example.com/some/very/long/path'
    normalized = module._normalize_label_text(  # noqa: SLF001
        value,
        max_segment_len=8,
    )
    assert normalized == value


def test_normalize_label_text_respects_existing_breaks_when_within_limit() -> None:
    value = 'Short<br/>Label'
    normalized = module._normalize_label_text(  # noqa: SLF001
        value,
        max_segment_len=8,
    )
    assert normalized == value


def test_run_writes_normalized_mermaid_labels_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '```mermaid',
        'A["This is a very very long mermaid label"] --> B["ok"]',
        '```',
    ]
    target.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    expected_lines, _, _ = module._normalize_lines(lines, max_segment_len=12)  # noqa: SLF001
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda _root, **_kwargs: [target])

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            check=False,
            max_segment_len=12,
            paths=[target],
        )
    )

    assert code == 0
    assert captured == {
        'path': target,
        'content': '\n'.join(expected_lines).rstrip('\n') + '\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }
