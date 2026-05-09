"""Focused tests for format-style pre-commit helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.config.format_style.engines.pre_commit as format_style_pre_commit

# ============================================================================
# Tests
# ============================================================================


def test_collect_hooks_parses_inline_args() -> None:
    content = """repos:
- repo: local
  hooks:
  - id: pretty-format-json
    args: [--autofix, --indent, "2", --no-sort-keys]
  - id: mixed-line-ending
    args: [--fix=lf]
"""
    hooks = format_style_pre_commit.collect_hooks(content)
    assert hooks is not None
    assert hooks['pretty-format-json']['args'] == ['--autofix', '--indent', '2', '--no-sort-keys']
    assert hooks['mixed-line-ending']['args'] == ['--fix=lf']


def test_collect_hooks_parses_multiline_args() -> None:
    content = """repos:
- repo: local
  hooks:
  - id: mixed-line-ending
    args:
      - --fix
      - lf
"""
    hooks = format_style_pre_commit.collect_hooks(content)
    assert hooks is not None
    assert hooks['mixed-line-ending']['args'] == ['--fix', 'lf']


def test_check_json_style_reports_missing_indent() -> None:
    hooks = {'pretty-format-json': {'args': ['--autofix', '--indent', '4', '--no-sort-keys']}}
    issues = []
    format_style_pre_commit.check_json_style(
        issues,
        {'indent': 2, 'sort_keys': False},
        hooks,
    )
    assert 'pretty-format-json indent must match .config/lint/toml/format-style.toml' in issues


def test_check_yaml_style_requires_hook() -> None:
    issues = []
    format_style_pre_commit.check_yaml_style(
        issues,
        {'indent': 2, 'preserve_quotes': True},
        {},
    )
    assert 'Missing pre-commit hook: pretty-format-yaml' in issues


def test_check_line_endings_accepts_flag_value_pair() -> None:
    hooks = {'mixed-line-ending': {'args': ['--fix', 'lf']}}
    issues = []
    format_style_pre_commit.check_line_endings(
        issues,
        {'newline': 'lf'},
        hooks,
    )
    assert issues == []


def test_check_final_newline_requires_eof_hook() -> None:
    issues = []
    format_style_pre_commit.check_final_newline(
        issues,
        {'final_newline': True},
        {'mixed-line-ending': {'args': ['--fix=lf']}},
    )
    assert 'end-of-file-fixer hook must enforce final_newline per format-style.toml' in issues
