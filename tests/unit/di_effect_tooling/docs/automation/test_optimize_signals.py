"""Tests for docs auto-optimization signal extraction runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.automation.optimize.signals as optimize_signals

# ============================================================================
# Tests
# ============================================================================


def test_extract_mermaid_blocks_detects_multiple_blocks() -> None:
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

    blocks = optimize_signals._extract_mermaid_blocks(text)  # noqa: SLF001

    assert len(blocks) == 2
    assert 'flowchart LR' in blocks[0]
    assert 'sequenceDiagram' in blocks[1]


def test_count_compact_metric_lines_requires_three_labels() -> None:
    lines = [
        '**Total**: 10 **Coverage**: 95% **Quality**: Stable',
        '- **Total**: 10 **Coverage**: 95% **Quality**: Stable',
        '**Problem**: A **Solution**: B',
    ]

    count = optimize_signals._count_compact_metric_lines(lines)  # noqa: SLF001

    assert count == 1


def test_analyze_scope_collects_markdown_and_mermaid_signals(tmp_path: Path) -> None:
    path = tmp_path / 'README.md'
    path.write_text(
        (
            '# Demo\n\n'
            '**Total**: 39 **Coverage**: 100% **Quality**: Production\n\n'
            '```mermaid\n'
            '%%{init: {"theme":"neutral","flowchart":{"defaultRenderer":"dagre","nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%\n'
            'flowchart LR\n'
            'A["A very very long mermaid label"] --> B["ok"]\n'
            '```\n'
        ),
        encoding='utf-8',
    )

    payload = optimize_signals.analyze_scope(scope=[path], root=tmp_path)
    totals = payload['totals']

    assert totals['markdown_compact_metric_lines'] == 1
    assert totals['mermaid_blocks'] == 1
    assert totals['mermaid_inline_default_renderer'] == 1
    assert totals['mermaid_inline_default_renderer_redundant'] == 0
    assert totals['mermaid_inline_default_renderer_override'] == 1
    assert totals['mermaid_inline_neutral_theme'] == 1
    assert totals['mermaid_compact_spacing_overrides'] == 1
    assert totals['mermaid_long_labels'] >= 1


def test_analyze_scope_classifies_redundant_inline_renderer_by_global_config(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / '.config' / 'lint' / 'markdown' / 'mermaid.json'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        '{"flowchart": {"defaultRenderer": "elk"}}\n',
        encoding='utf-8',
    )
    path = tmp_path / 'README.md'
    path.write_text(
        '\n'.join(
            [
                '```mermaid',
                '%%{init: {"flowchart":{"defaultRenderer":"elk"}}}%%',
                'flowchart LR',
                'A --> B',
                '```',
                '',
            ]
        ),
        encoding='utf-8',
    )

    payload = optimize_signals.analyze_scope(scope=[path], root=tmp_path)
    totals = payload['totals']

    assert totals['mermaid_inline_default_renderer'] == 1
    assert totals['mermaid_inline_default_renderer_redundant'] == 1
    assert totals['mermaid_inline_default_renderer_override'] == 0


def test_count_long_mermaid_labels_ignores_br_wrapped_segments() -> None:
    block = 'flowchart LR\nA["Stage 1 ·<br/>Foundations"] --> B["ok"]\n'

    count = optimize_signals._count_long_mermaid_labels(block, limit=18)  # noqa: SLF001

    assert count == 0


def test_count_compact_spacing_overrides_detects_old_spacing() -> None:
    block = (
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%\n'
        'flowchart LR\n'
        'A --> B\n'
    )

    count = optimize_signals._count_compact_spacing_overrides(  # noqa: SLF001
        block,
        spacing_baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )

    assert count == 1
