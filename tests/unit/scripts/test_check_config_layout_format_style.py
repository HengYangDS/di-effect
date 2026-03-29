"""Focused tests for config-layout format-style helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.config_layout_format_style as config_layout_format_style

# ============================================================================
# Tests
# ============================================================================


def test_collect_pre_commit_hooks_parses_inline_args():
    content = """repos:
- repo: local
  hooks:
  - id: pretty-format-json
    args: [--autofix, --indent, "2", --no-sort-keys]
  - id: mixed-line-ending
    args: [--fix=lf]
"""
    hooks = config_layout_format_style._collect_pre_commit_hooks(content)  # noqa: SLF001
    assert hooks['pretty-format-json']['args'] == ['--autofix', '--indent', '2', '--no-sort-keys']
    assert hooks['mixed-line-ending']['args'] == ['--fix=lf']


def test_collect_pre_commit_hooks_parses_multiline_args():
    content = """repos:
- repo: local
  hooks:
  - id: mixed-line-ending
    args:
      - --fix
      - lf
"""
    hooks = config_layout_format_style._collect_pre_commit_hooks(content)  # noqa: SLF001
    assert hooks['mixed-line-ending']['args'] == ['--fix', 'lf']


def test_check_pre_commit_json_style_reports_missing_indent():
    hooks = {'pretty-format-json': {'args': ['--autofix', '--indent', '4', '--no-sort-keys']}}
    issues = []
    config_layout_format_style._check_pre_commit_json_style(  # noqa: SLF001
        issues,
        {'indent': 2, 'sort_keys': False},
        hooks,
    )
    assert 'pretty-format-json indent must match .config/lint/toml/format-style.toml' in issues


def test_check_pre_commit_yaml_style_requires_hook():
    issues = []
    config_layout_format_style._check_pre_commit_yaml_style(  # noqa: SLF001
        issues,
        {'indent': 2, 'preserve_quotes': True},
        {},
    )
    assert 'Missing pre-commit hook: pretty-format-yaml' in issues


def test_check_pre_commit_line_endings_accepts_flag_value_pair():
    hooks = {'mixed-line-ending': {'args': ['--fix', 'lf']}}
    issues = []
    config_layout_format_style._check_pre_commit_line_endings(  # noqa: SLF001
        issues,
        {'newline': 'lf'},
        hooks,
    )
    assert issues == []


def test_check_pre_commit_final_newline_requires_eof_hook():
    issues = []
    config_layout_format_style._check_pre_commit_final_newline(  # noqa: SLF001
        issues,
        {'final_newline': True},
        {'mixed-line-ending': {'args': ['--fix=lf']}},
    )
    assert 'end-of-file-fixer hook must enforce final_newline per format-style.toml' in issues


def test_check_markdown_style_consistency_reports_wrap_mismatch():
    issues = []
    config_layout_format_style._check_markdown_style_consistency(  # noqa: SLF001
        issues,
        {'newline': 'lf'},
        {'line_length': 100, 'ordered_list_style': 'one'},
        {'wrap': 120, 'end_of_line': 'lf', 'number': True},
    )
    assert (
        'mdformat wrap must match .config/lint/toml/format-style.toml [markdown.line_length]'
        in issues
    )


def test_check_markdownlint_style_consistency_reports_marker_mismatch():
    issues = []
    config_layout_format_style._check_markdownlint_style_consistency(  # noqa: SLF001
        issues,
        {'unordered_list_style': 'dash'},
        {'config': {'MD004': {'style': 'asterisk'}}},
    )
    assert (
        'markdownlint MD004.style must match .config/lint/toml/format-style.toml [markdown.unordered_list_style]'
        in issues
    )


def test_check_yamllint_style_consistency_reports_line_length_mismatch():
    issues = []
    config_layout_format_style._check_yamllint_style_consistency(  # noqa: SLF001
        issues,
        {'line_length': 500, 'indent_sequences': 'consistent'},
        {'rules': {'line-length': {'max': 160}, 'indentation': {'indent-sequences': 'consistent'}}},
    )
    assert (
        'yamllint line-length.max must match .config/lint/toml/format-style.toml [line_length]'
        in issues
    )


def test_line_has_multi_item_inline_array_detects_multiple_entries():
    assert config_layout_format_style._line_has_multi_item_inline_array(  # noqa: SLF001
        'extensions = ["gfm", "frontmatter", "tables"]',
        2,
    )


def test_line_has_multi_item_inline_array_handles_commas_inside_string():
    assert not config_layout_format_style._line_has_multi_item_inline_array(  # noqa: SLF001
        'item = ["networkx>=2.5,<3.0"]',
        2,
    )


def test_check_principle_consistency_reports_tiered_line_width_violation():
    issues = []
    config_layout_format_style._check_principle_consistency(  # noqa: SLF001
        issues,
        style_principles={'tiered_line_width': True},
        style_global={'column_width': 120},
        style_toml={},
        style_json={},
        style_yaml={'line_length': 100},
        style_markdown={'line_length': 110},
    )
    assert (
        'principles.tiered_line_width requires markdown.line_length <= global.column_width <= yaml.line_length'
        in issues
    )


def test_check_principle_consistency_reports_deterministic_list_violation():
    issues = []
    config_layout_format_style._check_principle_consistency(  # noqa: SLF001
        issues,
        style_principles={'deterministic_lists': True},
        style_global={},
        style_toml={},
        style_json={},
        style_yaml={},
        style_markdown={'ordered_list_style': 'ordered', 'unordered_list_style': 'asterisk'},
    )
    assert 'principles.deterministic_lists requires markdown.ordered_list_style = "one"' in issues
    assert (
        'principles.deterministic_lists requires markdown.unordered_list_style = "dash"' in issues
    )
