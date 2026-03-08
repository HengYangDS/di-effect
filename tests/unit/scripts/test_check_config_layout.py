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


def test_check_markdown_style_consistency_reports_wrap_mismatch():
    issues = []
    check_config_layout._check_markdown_style_consistency(  # noqa: SLF001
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
    check_config_layout._check_markdownlint_style_consistency(  # noqa: SLF001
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
    check_config_layout._check_yamllint_style_consistency(  # noqa: SLF001
        issues,
        {'line_length': 500, 'indent_sequences': 'consistent'},
        {'rules': {'line-length': {'max': 160}, 'indentation': {'indent-sequences': 'consistent'}}},
    )
    assert (
        'yamllint line-length.max must match .config/lint/toml/format-style.toml [line_length]'
        in issues
    )


def test_line_has_multi_item_inline_array_detects_multiple_entries():
    assert check_config_layout._line_has_multi_item_inline_array(  # noqa: SLF001
        'extensions = ["gfm", "frontmatter", "tables"]',
        2,
    )


def test_line_has_multi_item_inline_array_handles_commas_inside_string():
    assert not check_config_layout._line_has_multi_item_inline_array(  # noqa: SLF001
        'item = ["networkx>=2.5,<3.0"]',
        2,
    )


def test_check_principle_consistency_reports_tiered_line_width_violation():
    issues = []
    check_config_layout._check_principle_consistency(  # noqa: SLF001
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
    check_config_layout._check_principle_consistency(  # noqa: SLF001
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


def test_check_learning_automation_config_passes(tmp_path):
    automation_dir = tmp_path / '.config' / 'tooling' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    (automation_dir / 'learning.toml').write_text(
        '\n'.join(
            [
                '[learning]',
                'allowlist = ["docs.python.org", "platform.openai.com"]',
                'sources = [',
                '  "https://docs.python.org/3/library/pathlib.html",',
                '  "https://platform.openai.com/docs/guides/agents",',
                ']',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = check_config_layout._check_learning_automation_config(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_learning_automation_config_reports_non_allowlisted_host(tmp_path):
    automation_dir = tmp_path / '.config' / 'tooling' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    (automation_dir / 'learning.toml').write_text(
        '\n'.join(
            [
                '[learning]',
                'allowlist = ["docs.python.org"]',
                'sources = [',
                '  "https://docs.python.org/3/",',
                '  "https://example.com/docs",',
                ']',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = check_config_layout._check_learning_automation_config(tmp_path)  # noqa: SLF001
    assert any('not allowlisted' in issue for issue in issues)


def test_check_learning_automation_config_reports_invalid_allowlist_entry(tmp_path):
    automation_dir = tmp_path / '.config' / 'tooling' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    (automation_dir / 'learning.toml').write_text(
        '\n'.join(
            [
                '[learning]',
                'allowlist = ["https://docs.python.org/3/"]',
                'sources = ["https://docs.python.org/3/"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = check_config_layout._check_learning_automation_config(tmp_path)  # noqa: SLF001
    assert any('bare domain' in issue for issue in issues)


def test_check_learning_automation_config_reports_legacy_txt_paths(tmp_path):
    automation_dir = tmp_path / '.config' / 'tooling' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    (automation_dir / 'learning.toml').write_text(
        '\n'.join(
            [
                '[learning]',
                'allowlist = ["docs.python.org"]',
                'sources = ["https://docs.python.org/3/"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (automation_dir / 'learning_allowlist.txt').write_text('docs.python.org\n', encoding='utf-8')
    issues = check_config_layout._check_learning_automation_config(tmp_path)  # noqa: SLF001
    assert any('Deprecated learning config path still exists' in issue for issue in issues)


def test_check_agent_automation_config_flags_txt(tmp_path):
    automation_dir = tmp_path / '.config' / 'tooling' / 'agents' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    (automation_dir / 'rules.txt').write_text('legacy=true\n', encoding='utf-8')
    issues = check_config_layout._check_agent_automation_config(tmp_path)  # noqa: SLF001
    assert any('Deprecated text automation config path still exists' in issue for issue in issues)


def test_check_agent_automation_config_accepts_toml(tmp_path):
    automation_dir = tmp_path / '.config' / 'tooling' / 'agents' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    (automation_dir / 'rules.toml').write_text('[rules]\nenabled = true\n', encoding='utf-8')
    issues = check_config_layout._check_agent_automation_config(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tooling_repo_registries_reports_missing_files(tmp_path):
    issues = check_config_layout._check_tooling_repo_registries(tmp_path)  # noqa: SLF001
    assert any('Missing section governance policy' in issue for issue in issues)
    assert any('Missing format selection policy' in issue for issue in issues)
    assert any('Missing format exception registry' in issue for issue in issues)
    assert any('Missing section governance exception registry' in issue for issue in issues)
    assert any('Missing owner mapping registry' in issue for issue in issues)
    assert any('Missing lint/doc gates policy' in issue for issue in issues)
    assert any('Missing execution boundary policy' in issue for issue in issues)
    assert any('Missing bom check policy' in issue for issue in issues)
    assert any('Missing config layout policy' in issue for issue in issues)
    assert any('Missing commit message policy' in issue for issue in issues)
    assert any('Missing ci template consistency policy' in issue for issue in issues)
    assert any('Missing doc naming policy' in issue for issue in issues)
    assert any('Missing root artifacts policy' in issue for issue in issues)
    assert any('Missing spec deltas policy' in issue for issue in issues)
    assert any('Missing repo layout policy' in issue for issue in issues)
    assert any('Missing resource rules policy' in issue for issue in issues)
    assert any('Missing script literals policy' in issue for issue in issues)
    assert any('Missing cli framework policy' in issue for issue in issues)
    assert any('Missing cli config policy' in issue for issue in issues)
    assert any('Missing diff coverage policy' in issue for issue in issues)
    assert any('Missing doc format policy' in issue for issue in issues)
    assert any('Missing compat imports policy' in issue for issue in issues)
    assert any('Missing compat public api policy' in issue for issue in issues)
    assert any('Missing markdown lint policy' in issue for issue in issues)
    assert any('Missing internal imports policy' in issue for issue in issues)
    assert any('Missing tier dependencies policy' in issue for issue in issues)
    assert any('Missing doc registry policy' in issue for issue in issues)
    assert any('Missing optional dependencies policy' in issue for issue in issues)
    assert any('Missing artifacts policy' in issue for issue in issues)
    assert any('Missing doc freshness policy' in issue for issue in issues)
    assert any('Missing pipeline specs policy' in issue for issue in issues)
    assert any('Missing doc size policy' in issue for issue in issues)
    assert any('Missing doc metrics policy' in issue for issue in issues)
    assert any('Missing doc uniqueness policy' in issue for issue in issues)
    assert any('Missing doc anchors policy' in issue for issue in issues)
    assert any('Missing doc native markdown policy' in issue for issue in issues)
    assert any('Missing package build targets policy' in issue for issue in issues)
    assert any('Missing package data layout policy' in issue for issue in issues)
    assert any('Missing package metadata policy' in issue for issue in issues)
    assert any('Missing noncanonical artifact paths policy' in issue for issue in issues)
    assert any('Missing governance reporting policy' in issue for issue in issues)
    assert any('Missing python 3.6 compatibility policy' in issue for issue in issues)
    assert any('Missing ty baseline policy' in issue for issue in issues)


def test_check_tooling_repo_registries_accepts_valid_files(tmp_path):
    repo_dir = tmp_path / '.config' / 'tooling' / 'repo'
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / 'section_governance.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'format_selection.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'format_exceptions.toml').write_text(
        '[[exceptions]]\npath = "a.txt"\n', encoding='utf-8'
    )
    (repo_dir / 'section_governance_exceptions.toml').write_text(
        '[[exceptions]]\npath = "a.txt"\nowner = "team"\nreason = "legacy"\nexpires_on = "2026-12-31"\n',
        encoding='utf-8',
    )
    (repo_dir / 'owners.toml').write_text(
        '[[rules]]\npattern = "*"\nowners = ["team"]\n', encoding='utf-8'
    )
    (repo_dir / 'lint_gates.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'execution_boundary.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'bom.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'config_layout.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'commit_message.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'ci_template_consistency.toml').write_text(
        '[meta]\nversion = 1\n', encoding='utf-8'
    )
    (repo_dir / 'doc_naming.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'root_artifacts.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'spec_deltas.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'layout.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'resource_rules.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'script_literals.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'path_resolution_wrappers.toml').write_text(
        '[meta]\nversion = 1\n', encoding='utf-8'
    )
    (repo_dir / 'script_private_access.toml').write_text(
        '[meta]\nversion = 1\n', encoding='utf-8'
    )
    (repo_dir / 'cli_framework.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'cli_config.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'diff_coverage.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_format.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'compat_imports.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'compat_public_api.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'markdown_lint.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'internal_imports.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'tier_dependencies.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_registry.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'optional_dependencies.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'artifacts.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_freshness.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'pipeline_specs.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_size.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_metrics.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_uniqueness.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_anchors.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_native_markdown.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'package_build_targets.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'package_data_layout.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'package_metadata.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'noncanonical_artifact_paths.toml').write_text(
        '[meta]\nversion = 1\n', encoding='utf-8'
    )
    (repo_dir / 'governance_reporting.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'py36_compat.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'ty_baseline.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    issues = check_config_layout._check_tooling_repo_registries(tmp_path)  # noqa: SLF001
    assert issues == []
