"""Tests for scripts.maintenance.auto_optimize_docs."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import auto_optimize_docs

# ============================================================================
# Tests
# ============================================================================


def test_extract_mermaid_blocks_detects_multiple_blocks():
    text = (
        '# Title\n\n'
        '```mermaid\n'
        'flowchart LR\n'
        'A --> B\n'
        '```\n\n'
        '```mermaid\n'
        'sequenceDiagram\n'
        'A->>B: hi\n'
        '```\n'
    )
    blocks = auto_optimize_docs._extract_mermaid_blocks(text)  # noqa: SLF001
    assert len(blocks) == 2
    assert 'flowchart LR' in blocks[0]
    assert 'sequenceDiagram' in blocks[1]


def test_count_compact_metric_lines_requires_three_labels():
    lines = [
        '**Total**: 10 **Coverage**: 95% **Quality**: Stable',
        '- **Total**: 10 **Coverage**: 95% **Quality**: Stable',
        '**Problem**: A **Solution**: B',
    ]
    count = auto_optimize_docs._count_compact_metric_lines(lines)  # noqa: SLF001
    assert count == 1


def test_analyze_scope_collects_markdown_and_mermaid_signals(tmp_path):
    path = tmp_path / 'README.md'
    path.write_text(
        (
            '# Demo\n\n'
            '**Total**: 39 **Coverage**: 100% **Quality**: Production\n\n'
            '```mermaid\n'
            '%%{init: {"theme":"neutral","flowchart":{"defaultRenderer":"dagre"}}}%%\n'
            'flowchart LR\n'
            'A["A very very long mermaid label"] --> B["ok"]\n'
            '```\n'
        ),
        encoding='utf-8',
    )
    payload = auto_optimize_docs._analyze_scope(scope=[path], root=tmp_path)  # noqa: SLF001
    totals = payload['totals']
    assert totals['markdown_compact_metric_lines'] == 1
    assert totals['mermaid_blocks'] == 1
    assert totals['mermaid_inline_default_renderer'] == 1
    assert totals['mermaid_legacy_neutral_theme'] == 1
    assert totals['mermaid_long_labels'] >= 1


def test_remaining_opportunities_sums_actionable_totals():
    payload = {
        'totals': {
            'mermaid_inline_default_renderer': 2,
            'mermaid_legacy_neutral_theme': 1,
            'markdown_compact_metric_lines': 3,
        }
    }
    remaining = auto_optimize_docs._remaining_opportunities(payload)  # noqa: SLF001
    assert remaining == 6
