"""Focused tests for format-style markdown and YAML helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import yaml

import di_effect_tooling.repo.config.format_style.engines.markdown as format_style_markdown
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_MARKDOWNLINT_CONFIGS = (
    Path('.config/lint/markdown/.markdownlint-cli2.yaml'),
    Path('.config/lint/markdown/strict.markdownlint-cli2.yaml'),
)

# ============================================================================
# Tests
# ============================================================================


def test_check_mdformat_style_consistency_reports_wrap_mismatch() -> None:
    issues = []
    format_style_markdown.check_mdformat_style_consistency(
        issues,
        {'newline': 'lf'},
        {'line_length': 100, 'ordered_list_style': 'ordered'},
        {'wrap': 120, 'end_of_line': 'lf', 'number': True},
    )
    assert (
        'mdformat wrap must match .config/lint/toml/format-style.toml [markdown.line_length]'
        in issues
    )


def test_check_mdformat_style_consistency_rejects_numbering_for_one_style_lists() -> None:
    issues = []
    format_style_markdown.check_mdformat_style_consistency(
        issues,
        {'newline': 'lf'},
        {'line_length': 100, 'ordered_list_style': 'one'},
        {'wrap': 100, 'end_of_line': 'lf', 'number': True},
    )

    assert 'mdformat number must be false when markdown.ordered_list_style is "one"' in issues


def test_check_mdformat_style_consistency_requires_numbering_for_ordered_lists() -> None:
    issues = []
    format_style_markdown.check_mdformat_style_consistency(
        issues,
        {'newline': 'lf'},
        {'line_length': 100, 'ordered_list_style': 'ordered'},
        {'wrap': 100, 'end_of_line': 'lf', 'number': False},
    )

    assert 'mdformat number must be true when markdown.ordered_list_style is "ordered"' in issues


def test_check_markdownlint_style_consistency_reports_marker_mismatch() -> None:
    issues = []
    format_style_markdown.check_markdownlint_style_consistency(
        issues,
        {'unordered_list_style': 'dash'},
        {'config': {'MD004': {'style': 'asterisk'}}},
    )
    assert (
        'markdownlint MD004.style must match .config/lint/toml/format-style.toml '
        '[markdown.unordered_list_style]' in issues
    )


def test_markdownlint_configs_ignore_gitlab_local_runtime_root() -> None:
    root = repository_root()
    for rel_path in _MARKDOWNLINT_CONFIGS:
        payload = yaml.safe_load((root / rel_path).read_text(encoding='utf-8'))

        assert '.gitlab-ci-local/**' in payload['ignores']


def test_check_yamllint_style_consistency_reports_line_length_mismatch() -> None:
    issues = []
    format_style_markdown.check_yamllint_style_consistency(
        issues,
        {'line_length': 500, 'indent_sequences': 'consistent'},
        {'rules': {'line-length': {'max': 160}, 'indentation': {'indent-sequences': 'consistent'}}},
    )
    assert (
        'yamllint line-length.max must match .config/lint/toml/format-style.toml [line_length]'
        in issues
    )
