"""Tests for di_effect_tooling.docs.normalize.mermaid.inline_renderer."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.normalize.mermaid.inline_renderer as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_normalize_init_line_removes_redundant_renderer_and_keeps_payload() -> None:
    line = '%%{init: {"flowchart":{"defaultRenderer":"elk","nodeSpacing":44},"theme":"base"}}%%'
    updated, changed, removed = module._normalize_init_line(  # noqa: SLF001
        line,
        global_renderer='elk',
    )
    assert changed is True
    assert removed == 1
    assert updated == '%%{init: {"flowchart": {"nodeSpacing": 44}, "theme": "base"}}%%'


def test_normalize_init_line_keeps_intentional_override() -> None:
    line = '%%{init: {"flowchart":{"defaultRenderer":"dagre"}}}%%'
    updated, changed, removed = module._normalize_init_line(  # noqa: SLF001
        line,
        global_renderer='elk',
    )
    assert updated == line
    assert changed is False
    assert removed == 0


def test_normalize_init_line_removes_entire_line_when_payload_empty() -> None:
    line = '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%'
    updated, changed, removed = module._normalize_init_line(  # noqa: SLF001
        line,
        global_renderer='elk',
    )
    assert updated is None
    assert changed is True
    assert removed == 1


def test_normalize_lines_updates_only_inside_mermaid_fences() -> None:
    lines = [
        '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%',
        '```mermaid',
        '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%',
        'flowchart LR',
        'A --> B',
        '```',
    ]
    normalized, changed, removed = module._normalize_lines(  # noqa: SLF001
        lines,
        global_renderer='elk',
    )
    assert changed is True
    assert removed == 1
    assert normalized[0] == lines[0]
    assert '%%{init:' not in '\n'.join(normalized[1:5])


def test_run_writes_normalized_mermaid_renderer_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '```mermaid',
        '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%',
        '```',
    ]
    target.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    expected_lines, _, _ = module._normalize_lines(lines, global_renderer='elk')  # noqa: SLF001
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda _root, **_kwargs: [target])
    monkeypatch.setattr(module, '_read_global_renderer', lambda **_kwargs: 'elk')

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            check=False,
            mermaid_config=module.DEFAULT_MERMAID_CONFIG,
            paths=[target],
        )
    )

    assert code == 0
    assert captured == {
        'path': target,
        'content': '\n'.join(expected_lines) + '\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }
