"""Tests for docs auto-optimization planning runtime."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.docs.automation.optimize.planning as optimize_planning
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_count_remaining_opportunities_sums_actionable_totals() -> None:
    payload = {
        'totals': {
            'mermaid_inline_default_renderer_redundant': 2,
            'mermaid_inline_default_renderer_override': 5,
            'mermaid_inline_neutral_theme': 1,
            'mermaid_compact_spacing_overrides': 3,
            'mermaid_long_labels': 4,
            'markdown_compact_metric_lines': 3,
        }
    }

    remaining = optimize_planning.count_remaining_opportunities(payload)

    assert remaining == 13


def test_build_action_specs_skips_mermaid_pipeline_without_actionable_renderer_signals() -> None:
    options = TestNamespace(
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
            'mermaid_inline_neutral_theme': 0,
            'mermaid_long_labels': 0,
        }
    }

    specs = optimize_planning.build_action_specs(
        detected=detected,
        options=options,
        rel_scope=['examples/README.md'],
    )

    assert specs == []


def test_build_action_specs_adds_inline_renderer_normalizer_without_pipeline_for_redundant_inline() -> (
    None
):
    options = TestNamespace(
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
            'mermaid_inline_neutral_theme': 0,
            'mermaid_long_labels': 0,
        }
    }

    specs = optimize_planning.build_action_specs(
        detected=detected,
        options=options,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]

    assert 'Normalize Mermaid redundant inline renderer' in labels
    assert 'Mermaid auto optimization' not in labels


def test_build_action_specs_adds_spacing_normalizer_when_compact_spacing_exists() -> None:
    options = TestNamespace(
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
            'mermaid_inline_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 1,
            'mermaid_long_labels': 0,
        }
    }

    specs = optimize_planning.build_action_specs(
        detected=detected,
        options=options,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]

    assert 'Normalize Mermaid compact spacing overrides' in labels
    assert 'Mermaid auto optimization' not in labels


def test_build_check_specs_skips_mermaid_render_without_actionable_renderer_signals() -> None:
    options = TestNamespace(
        lint_checks=True,
        optimize_mermaid=True,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_inline_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 0,
            'mermaid_long_labels': 0,
        }
    }

    specs = optimize_planning.build_check_specs(
        detected=detected,
        options=options,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]

    assert 'Check Mermaid render' not in labels


def test_build_action_specs_adds_mermaid_label_normalization_when_long_labels_exist() -> None:
    options = TestNamespace(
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
            'mermaid_inline_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 0,
            'mermaid_long_labels': 2,
        }
    }

    specs = optimize_planning.build_action_specs(
        detected=detected,
        options=options,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]

    assert 'Normalize Mermaid long labels' in labels
    assert 'Mermaid auto optimization' not in labels


def test_build_check_specs_adds_mermaid_label_len_check_when_long_labels_exist() -> None:
    options = TestNamespace(
        lint_checks=True,
        optimize_mermaid=True,
    )
    detected = {
        'totals': {
            'mermaid_blocks': 1,
            'mermaid_inline_default_renderer': 0,
            'mermaid_inline_default_renderer_redundant': 0,
            'mermaid_inline_neutral_theme': 0,
            'mermaid_compact_spacing_overrides': 0,
            'mermaid_long_labels': 1,
        }
    }

    specs = optimize_planning.build_check_specs(
        detected=detected,
        options=options,
        rel_scope=['examples/README.md'],
    )
    labels = [spec.label for spec in specs]

    assert 'Check Mermaid label length' in labels
    assert 'Check Mermaid render' not in labels
