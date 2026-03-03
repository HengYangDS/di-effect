"""Tests for scripts.maintenance.normalize_mermaid_inline_renderer."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import normalize_mermaid_inline_renderer

# ============================================================================
# Tests
# ============================================================================


def test_normalize_init_line_removes_redundant_renderer_and_keeps_payload():
    line = '%%{init: {"flowchart":{"defaultRenderer":"elk","nodeSpacing":44},"theme":"base"}}%%'
    updated, changed, removed = normalize_mermaid_inline_renderer._normalize_init_line(  # noqa: SLF001
        line,
        global_renderer='elk',
    )
    assert changed is True
    assert removed == 1
    assert updated == '%%{init: {"flowchart": {"nodeSpacing": 44}, "theme": "base"}}%%'


def test_normalize_init_line_keeps_intentional_override():
    line = '%%{init: {"flowchart":{"defaultRenderer":"dagre"}}}%%'
    updated, changed, removed = normalize_mermaid_inline_renderer._normalize_init_line(  # noqa: SLF001
        line,
        global_renderer='elk',
    )
    assert updated == line
    assert changed is False
    assert removed == 0


def test_normalize_init_line_removes_entire_line_when_payload_empty():
    line = '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%'
    updated, changed, removed = normalize_mermaid_inline_renderer._normalize_init_line(  # noqa: SLF001
        line,
        global_renderer='elk',
    )
    assert updated is None
    assert changed is True
    assert removed == 1


def test_normalize_lines_updates_only_inside_mermaid_fences():
    lines = [
        '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%',
        '```mermaid',
        '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%',
        'flowchart LR',
        'A --> B',
        '```',
    ]
    normalized, changed, removed = normalize_mermaid_inline_renderer._normalize_lines(  # noqa: SLF001
        lines,
        global_renderer='elk',
    )
    assert changed is True
    assert removed == 1
    assert normalized[0] == lines[0]
    assert '%%{init:' not in '\n'.join(normalized[1:5])
