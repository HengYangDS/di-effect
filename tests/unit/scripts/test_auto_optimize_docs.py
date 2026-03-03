"""Tests for scripts.maintenance.auto_optimize_docs."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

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
            '%%{init: {"theme":"neutral","flowchart":{"defaultRenderer":"dagre","nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%\n'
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
    assert totals['mermaid_inline_default_renderer_redundant'] == 0
    assert totals['mermaid_inline_default_renderer_override'] == 1
    assert totals['mermaid_legacy_neutral_theme'] == 1
    assert totals['mermaid_compact_spacing_overrides'] == 1
    assert totals['mermaid_long_labels'] >= 1


def test_analyze_scope_classifies_redundant_inline_renderer_by_global_config(tmp_path):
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
    payload = auto_optimize_docs._analyze_scope(scope=[path], root=tmp_path)  # noqa: SLF001
    totals = payload['totals']
    assert totals['mermaid_inline_default_renderer'] == 1
    assert totals['mermaid_inline_default_renderer_redundant'] == 1
    assert totals['mermaid_inline_default_renderer_override'] == 0


def test_count_long_mermaid_labels_ignores_br_wrapped_segments():
    block = 'flowchart LR\nA["Stage 1 ·<br/>Foundations"] --> B["ok"]\n'
    count = auto_optimize_docs._count_long_mermaid_labels(block, limit=18)  # noqa: SLF001
    assert count == 0


def test_count_compact_spacing_overrides_detects_old_spacing():
    block = (
        '%%{init: {"flowchart":{"nodeSpacing":24,"rankSpacing":28,"padding":4}}}%%\n'
        'flowchart LR\n'
        'A --> B\n'
    )
    count = auto_optimize_docs._count_compact_spacing_overrides(  # noqa: SLF001
        block,
        spacing_baseline={'nodeSpacing': 36.0, 'rankSpacing': 44.0, 'padding': 8.0},
    )
    assert count == 1


def test_remaining_opportunities_sums_actionable_totals():
    payload = {
        'totals': {
            'mermaid_inline_default_renderer_redundant': 2,
            'mermaid_inline_default_renderer_override': 5,
            'mermaid_legacy_neutral_theme': 1,
            'mermaid_compact_spacing_overrides': 3,
            'mermaid_long_labels': 4,
            'markdown_compact_metric_lines': 3,
        }
    }
    remaining = auto_optimize_docs._remaining_opportunities(payload)  # noqa: SLF001
    assert remaining == 13


def test_build_action_specs_skips_mermaid_pipeline_without_actionable_renderer_signals():
    args = SimpleNamespace(
        optimize_markdown=False,
        optimize_mermaid=True,
        run_workflow=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        max_warnings=0,
        max_workflow_seconds=None,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 2,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_legacy_neutral_theme': 0,
            'mermaid_long_labels': 0,
        }
    }
    specs = auto_optimize_docs._build_action_specs(  # noqa: SLF001
        detected=detected,
        args=args,
        rel_scope=['examples/README.md'],
    )
    assert specs == []


def test_build_action_specs_adds_inline_renderer_normalizer_without_pipeline_for_redundant_inline():
    args = SimpleNamespace(
        optimize_markdown=False,
        optimize_mermaid=True,
        run_workflow=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        max_warnings=0,
        max_workflow_seconds=None,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 1,
            'mermaid_inline_default_renderer_redundant': 1,
            'mermaid_legacy_neutral_theme': 0,
            'mermaid_long_labels': 0,
        }
    }
    specs = auto_optimize_docs._build_action_specs(  # noqa: SLF001
        detected=detected,
        args=args,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]
    assert 'Normalize Mermaid redundant inline renderer' in labels
    assert 'Mermaid auto optimization' not in labels


def test_build_action_specs_adds_spacing_normalizer_when_compact_spacing_exists():
    args = SimpleNamespace(
        optimize_markdown=False,
        optimize_mermaid=True,
        run_workflow=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        max_warnings=0,
        max_workflow_seconds=None,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_legacy_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 1,
            'mermaid_long_labels': 0,
        }
    }
    specs = auto_optimize_docs._build_action_specs(  # noqa: SLF001
        detected=detected,
        args=args,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]
    assert 'Normalize Mermaid compact spacing overrides' in labels
    assert 'Mermaid auto optimization' not in labels


def test_build_check_specs_skips_mermaid_render_without_actionable_renderer_signals():
    args = SimpleNamespace(
        lint_checks=True,
        optimize_mermaid=True,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_legacy_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 0,
            'mermaid_long_labels': 0,
        }
    }
    specs = auto_optimize_docs._build_check_specs(  # noqa: SLF001
        detected=detected,
        args=args,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]
    assert 'Check Mermaid render' not in labels


def test_build_action_specs_adds_mermaid_label_normalization_when_long_labels_exist():
    args = SimpleNamespace(
        optimize_markdown=False,
        optimize_mermaid=True,
        run_workflow=True,
        workflow_skip_likec4=True,
        compare_cache=True,
        max_warnings=0,
        max_workflow_seconds=None,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_legacy_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 0,
            'mermaid_long_labels': 2,
        }
    }
    specs = auto_optimize_docs._build_action_specs(  # noqa: SLF001
        detected=detected,
        args=args,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]
    assert 'Normalize Mermaid long labels' in labels
    assert 'Mermaid auto optimization' not in labels


def test_build_check_specs_adds_mermaid_label_len_check_when_long_labels_exist():
    args = SimpleNamespace(
        lint_checks=True,
        optimize_mermaid=True,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_legacy_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 0,
            'mermaid_long_labels': 1,
        }
    }
    specs = auto_optimize_docs._build_check_specs(  # noqa: SLF001
        detected=detected,
        args=args,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]
    assert 'Check Mermaid label length' in labels
    assert 'Check Mermaid render' not in labels
