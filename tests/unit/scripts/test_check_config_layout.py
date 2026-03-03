"""Tests for scripts.checks.check_config_layout format-style helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_config_layout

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
    hooks = check_config_layout._collect_pre_commit_hooks(content)  # noqa: SLF001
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
    hooks = check_config_layout._collect_pre_commit_hooks(content)  # noqa: SLF001
    assert hooks['mixed-line-ending']['args'] == ['--fix', 'lf']


def test_check_pre_commit_json_style_reports_missing_indent():
    hooks = {'pretty-format-json': {'args': ['--autofix', '--indent', '4', '--no-sort-keys']}}
    issues = []
    check_config_layout._check_pre_commit_json_style(  # noqa: SLF001
        issues,
        {'indent': 2, 'sort_keys': False},
        hooks,
    )
    assert 'pretty-format-json indent must match .config/lint/toml/format-style.toml' in issues


def test_check_pre_commit_yaml_style_requires_hook():
    issues = []
    check_config_layout._check_pre_commit_yaml_style(  # noqa: SLF001
        issues,
        {'indent': 2, 'preserve_quotes': True},
        {},
    )
    assert 'Missing pre-commit hook: pretty-format-yaml' in issues


def test_check_pre_commit_line_endings_accepts_flag_value_pair():
    hooks = {'mixed-line-ending': {'args': ['--fix', 'lf']}}
    issues = []
    check_config_layout._check_pre_commit_line_endings(  # noqa: SLF001
        issues,
        {'newline': 'lf'},
        hooks,
    )
    assert issues == []


def test_check_pre_commit_final_newline_requires_eof_hook():
    issues = []
    check_config_layout._check_pre_commit_final_newline(  # noqa: SLF001
        issues,
        {'final_newline': True},
        {'mixed-line-ending': {'args': ['--fix=lf']}},
    )
    assert 'end-of-file-fixer hook must enforce final_newline per format-style.toml' in issues
