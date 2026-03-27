"""Tests for scripts.checks.check_config_layout format-style helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.env as repo_env
from scripts.checks import check_config_layout

# ============================================================================
# Helpers
# ============================================================================


def _build_tools_env_url(value_key: str, port: int, scheme: str = 'http') -> str:
    """Build one tools env URL from the tracked endpoint contract."""
    for contract in repo_env.TOOLS_ENV_ENDPOINT_PORT_CONTRACTS:
        if contract.get('value_key') != value_key:
            continue
        host = str(contract.get('host') or '').strip()
        path = str(contract.get('path') or '')
        return '{0}://{1}:{2}{3}'.format(scheme, host, port, path)
    message = 'Missing tools env endpoint contract for {0}'.format(value_key)
    raise AssertionError(message)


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


def test_resolve_changed_scope_uses_manifest_env(monkeypatch, tmp_path):
    monkeypatch.setenv(check_config_layout.CHANGED_FILES_MANIFEST_ENV, 'manifest.txt')
    monkeypatch.setattr(
        check_config_layout,
        'git_changed_files',
        lambda _root, base, head: [
            '.config/tooling/repo/import_boundary_contracts.toml',
            'scripts/demo.py',
        ],
    )

    result = check_config_layout._resolve_changed_scope(tmp_path)  # noqa: SLF001

    assert result == {'.config/tooling/repo/import_boundary_contracts.toml', 'scripts/demo.py'}


def test_scope_has_python_targets_ignores_config_only_scope():
    result = check_config_layout._scope_has_python_targets(  # noqa: SLF001
        {'.config/tooling/repo/import_boundary_contracts.toml'},
        scan_dirs=check_config_layout.RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS,
        allowed_files=check_config_layout.RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES,
    )

    assert result is False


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
    assert any('Missing action profile contracts' in issue for issue in issues)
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
    assert any('Missing import boundary contracts' in issue for issue in issues)
    assert any('Missing assembly dependency contracts' in issue for issue in issues)
    assert any('Missing module dependency contracts' in issue for issue in issues)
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
    (repo_dir / 'action_profile_contracts.toml').write_text(
        '[meta]\nversion = 1\n', encoding='utf-8'
    )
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
    (repo_dir / 'script_private_access.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'cli_framework.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'cli_config.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'diff_coverage.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'doc_format.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'compat_imports.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'compat_public_api.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'markdown_lint.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'import_boundary_contracts.toml').write_text(
        '[meta]\nversion = 1\n',
        encoding='utf-8',
    )
    (repo_dir / 'assembly_dependency_contracts.toml').write_text(
        '[meta]\nversion = 1\n', encoding='utf-8'
    )
    (repo_dir / 'module_dependency_contracts.toml').write_text(
        '[meta]\nversion = 1\n',
        encoding='utf-8',
    )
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


def test_check_tooling_repo_registries_accepts_utf8_sig_toml(monkeypatch, tmp_path):
    repo_dir = tmp_path / '.config' / 'tooling' / 'repo'
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / 'action_profile_contracts.toml').write_text(
        '[meta]\nversion = 1\n',
        encoding='utf-8-sig',
    )
    monkeypatch.setattr(
        check_config_layout,
        'TOOLING_REPO_REQUIRED_FILES',
        (('action_profile_contracts.toml', 'action profile contracts'),),
    )

    issues = check_config_layout._check_tooling_repo_registries(tmp_path)  # noqa: SLF001

    assert issues == []


def test_check_runtime_env_reports_tracked_local_override(tmp_path, monkeypatch):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')
    (env_dir / '.env.tools.local').write_text('A=2\n', encoding='utf-8')
    monkeypatch.setattr(check_config_layout, '_is_git_tracked', lambda *_: True)

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert any('Runtime env local override must be untracked' in issue for issue in issues)


def test_check_runtime_env_ignores_untracked_local_override(tmp_path, monkeypatch):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')
    (env_dir / '.env.tools.local').write_text('A=2\n', encoding='utf-8')
    monkeypatch.setattr(check_config_layout, '_is_git_tracked', lambda *_: False)

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert not any('Runtime env local override must be untracked' in issue for issue in issues)


def test_check_runtime_env_reports_machine_specific_absolute_path_in_example(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect/var/tools/mcp/memory/memory.db'
    (env_dir / '.env.tools.example').write_text(
        f'DATABASE_URL=sqlite:///{windows_path}\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert any('machine-specific absolute paths' in issue for issue in issues)


def test_check_runtime_env_accepts_platform_neutral_example(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_learning_automation_config_accepts_utf8_sig_toml(tmp_path):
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
        encoding='utf-8-sig',
    )

    issues = check_config_layout._check_learning_automation_config(tmp_path)  # noqa: SLF001

    assert issues == []


def test_check_runtime_env_reports_demo_password_literal_in_connection_string(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'AIRFLOW_DB_URL=postgresql+psycopg2://user:password@postgres:5432/db\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert any(
        'Runtime env connection string must not embed demo password literals' in issue
        and 'AIRFLOW_DB_URL' in issue
        for issue in issues
    )


def test_check_runtime_env_path_literals_reports_hardcoded_source_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'sample.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "DEFAULT_ENV_FILE = '.config/env/tools/.env.tools.local'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Runtime env path literal should use di_effect_tooling.repo.env constants' in issue
        and 'scripts/sample.py:1' in issue
        for issue in issues
    )


def test_check_runtime_env_path_literals_allows_canonical_env_module(tmp_path):
    env_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'env.py'
    )
    env_module.parent.mkdir(parents=True, exist_ok=True)
    env_module.write_text(
        "TOOLS_ENV_LOCAL_REL = '.config/env/tools/.env.tools.local'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_work_tracking_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'sample.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/work_tracking/demo.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_work_tracking_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Work-tracking artifact path literal should use di_effect_tooling.repo.work_tracking_defaults constants'
        in issue
        and 'scripts/sample.py:1' in issue
        for issue in issues
    )


def test_check_work_tracking_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'work_tracking_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "WORK_TRACKING_ARTIFACTS_ROOT = 'var/artifacts/work_tracking'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_work_tracking_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_docs_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'run_docs.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/docs/html'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_docs_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Docs artifact path literal should use di_effect_tooling.repo.docs_artifact_defaults constants'
        in issue
        and 'scripts/run/run_docs.py:1' in issue
        for issue in issues
    )


def test_check_docs_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'docs_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "DOCS_ARTIFACTS_ROOT = 'var/artifacts/docs'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_docs_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_openspec_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'run_spec_toolchain_probe.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/openspec/spec_toolchain_probe.live.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_openspec_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'OpenSpec artifact path literal should use di_effect_tooling.repo.openspec_artifact_defaults constants'
        in issue
        and 'scripts/run/run_spec_toolchain_probe.py:1' in issue
        for issue in issues
    )


def test_check_openspec_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'openspec_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "OPENSPEC_ARTIFACTS_ROOT = 'var/artifacts/openspec'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_openspec_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_handoff_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'checks' / 'check_handoff_recovery_contract.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/handoffs/recovery_contract.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_handoff_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Handoff artifact path literal should use di_effect_tooling.repo.collaboration_artifact_defaults constants'
        in issue
        and 'scripts/checks/check_handoff_recovery_contract.py:1' in issue
        for issue in issues
    )


def test_check_agentic_compliance_maintenance_artifact_path_literals_report_literals(tmp_path):
    script_path = tmp_path / 'scripts' / 'maintenance' / 'sample.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        '\n'.join(
            [
                "A = 'var/artifacts/agentic/visualizer/dashboard.json'",
                "B = 'var/artifacts/compliance/collaboration-hardening.json'",
                "C = 'var/artifacts/maintenance/style_opportunities.json'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    agentic_issues = check_config_layout._check_agentic_artifact_path_literals(tmp_path)  # noqa: SLF001
    compliance_issues = check_config_layout._check_compliance_artifact_path_literals(  # noqa: SLF001
        tmp_path
    )
    maintenance_issues = check_config_layout._check_maintenance_artifact_path_literals(  # noqa: SLF001
        tmp_path
    )

    assert any('Agentic artifact path literal should use' in issue for issue in agentic_issues)
    assert any(
        'Compliance artifact path literal should use' in issue for issue in compliance_issues
    )
    assert any(
        'Maintenance artifact path literal should use' in issue for issue in maintenance_issues
    )


def test_check_collaboration_artifact_path_literals_allow_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'collaboration_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        '\n'.join(
            [
                "HANDOFFS_ARTIFACTS_ROOT = 'var/artifacts/handoffs'",
                "AGENTIC_ARTIFACTS_ROOT = 'var/artifacts/agentic'",
                "COMPLIANCE_ARTIFACTS_ROOT = 'var/artifacts/compliance'",
                "MAINTENANCE_ARTIFACTS_ROOT = 'var/artifacts/maintenance'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    assert check_config_layout._check_handoff_artifact_path_literals(tmp_path) == []  # noqa: SLF001
    assert check_config_layout._check_agentic_artifact_path_literals(tmp_path) == []  # noqa: SLF001
    assert check_config_layout._check_compliance_artifact_path_literals(tmp_path) == []  # noqa: SLF001
    assert check_config_layout._check_maintenance_artifact_path_literals(tmp_path) == []  # noqa: SLF001


def test_check_learning_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'maintenance' / 'ingest_external_knowledge.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/learning/ingest_report.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_learning_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Learning artifact path literal should use di_effect_tooling.repo.learning_artifact_defaults constants'
        in issue
        and 'scripts/maintenance/ingest_external_knowledge.py:1' in issue
        for issue in issues
    )


def test_check_learning_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'learning_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "LEARNING_ARTIFACTS_ROOT = 'var/artifacts/learning'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_learning_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_completions_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'generate' / 'generate_completions.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/completions'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_completions_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Completions artifact path literal should use di_effect_tooling.repo.completions_artifact_defaults constants'
        in issue
        and 'scripts/generate/generate_completions.py:1' in issue
        for issue in issues
    )


def test_check_completions_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'completions_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "COMPLETIONS_ARTIFACTS_ROOT = 'var/artifacts/completions'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_completions_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_diagrams_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'run_grimp.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/diagrams/grimp/import-graph.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_diagrams_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Diagrams artifact path literal should use di_effect_tooling.repo.diagrams_artifact_defaults constants'
        in issue
        and 'scripts/run/run_grimp.py:1' in issue
        for issue in issues
    )


def test_check_diagrams_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'diagrams_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "DIAGRAMS_ARTIFACTS_ROOT = 'var/artifacts/diagrams'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_diagrams_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_golden_path_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'run_data_platform_golden_path.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/golden_path/demo.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_golden_path_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Golden-path artifact path literal should use di_effect_tooling.repo.golden_path_artifact_defaults constants'
        in issue
        and 'scripts/run/run_data_platform_golden_path.py:1' in issue
        for issue in issues
    )


def test_check_golden_path_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'golden_path_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "GOLDEN_PATH_ARTIFACTS_ROOT = 'var/artifacts/golden_path'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_golden_path_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_e2e_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'ops' / 'airflow_ops.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/e2e/airflow'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_e2e_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'E2E artifact path literal should use di_effect_tooling.repo.e2e_artifact_defaults constants'
        in issue
        and 'scripts/ops/airflow_ops.py:1' in issue
        for issue in issues
    )


def test_check_e2e_artifact_path_literals_allows_ssot_module(tmp_path):
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'e2e_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "E2E_ARTIFACTS_ROOT = 'var/artifacts/e2e'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_e2e_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_ir_cas_artifact_path_literals_reports_hardcoded_literal(tmp_path):
    script_path = tmp_path / 'scripts' / 'sample.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/ir-cas/pipeline-ir/demo.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_ir_cas_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'IR CAS artifact path literal should use di_effect_data.ir.constants constants' in issue
        and 'scripts/sample.py:1' in issue
        for issue in issues
    )


def test_check_ir_cas_artifact_path_literals_allows_package_constant_module(tmp_path):
    defaults_module = (
        tmp_path / 'packages' / 'di-effect-data' / 'src' / 'di_effect_data' / 'ir' / 'constants.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "DEFAULT_IR_CAS_ROOT = 'var/artifacts/ir-cas'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_ir_cas_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_contract_reports_missing_compose_key(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    compose_dir = tmp_path / 'tools' / 'sample'
    compose_dir.mkdir(parents=True, exist_ok=True)
    (compose_dir / 'docker-compose.sample.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  app:',
                '    environment:',
                '      A: ${A}',
                '      B: ${B:-2}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env contract missing key in .config/env/tools/.env.tools.example: B' in issue
        and 'tools/sample/docker-compose.sample.yml:5' in issue
        for issue in issues
    )


def test_check_tools_env_contract_accepts_declared_compose_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\nB=2\n', encoding='utf-8')

    compose_dir = tmp_path / 'tools' / 'sample'
    compose_dir.mkdir(parents=True, exist_ok=True)
    (compose_dir / 'docker-compose.sample.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  app:',
                '    environment:',
                '      A: ${A}',
                '      B: ${B:-2}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_contract_reports_missing_dbt_project_key(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    dbt_dir = tmp_path / 'tools' / 'dbt'
    dbt_dir.mkdir(parents=True, exist_ok=True)
    (dbt_dir / 'dbt_project.yml').write_text(
        'target-path: "{{ env_var(\'DI_EFFECT_DBT_VAR\') }}/target"\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env contract missing key in .config/env/tools/.env.tools.example: DI_EFFECT_DBT_VAR'
        in issue
        and 'tools/dbt/dbt_project.yml:1' in issue
        for issue in issues
    )


def test_check_tools_env_contract_ignores_escaped_compose_vars(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    compose_dir = tmp_path / 'tools' / 'sample'
    compose_dir.mkdir(parents=True, exist_ok=True)
    (compose_dir / 'docker-compose.sample.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  app:',
                '    command: test "$${B}" = "$${B}"',
                '    environment:',
                '      A: ${A}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_inline_defaults_reports_compose_default(tmp_path):
    compose_dir = tmp_path / 'tools' / 'sample'
    compose_dir.mkdir(parents=True, exist_ok=True)
    (compose_dir / 'docker-compose.sample.yml').write_text(
        'services:\n  app:\n    environment:\n      A: ${A:-1}\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_inline_defaults(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env default must live in .config/env/tools/.env.tools.example, not inline in'
        in issue
        and 'tools/sample/docker-compose.sample.yml:4' in issue
        and issue.endswith(': A')
        for issue in issues
    )


def test_check_tools_env_inline_defaults_reports_jinja_default(tmp_path):
    dbt_dir = tmp_path / 'tools' / 'dbt'
    dbt_dir.mkdir(parents=True, exist_ok=True)
    (dbt_dir / 'dbt_project.yml').write_text(
        "target-path: \"{{ env_var('DI_EFFECT_DBT_VAR', '../../var/tools/dbt') }}/target\"\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_inline_defaults(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env default must live in .config/env/tools/.env.tools.example, not inline in'
        in issue
        and 'tools/dbt/dbt_project.yml:1' in issue
        and issue.endswith(': DI_EFFECT_DBT_VAR')
        for issue in issues
    )


def test_check_tools_shell_env_defaults_reports_tracked_default_duplication(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    script_path = tmp_path / 'tools' / 'sample' / 'scripts' / 'run_sample.sh'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('VALUE="${A:-1}"\n', encoding='utf-8')

    issues = check_config_layout._check_tools_shell_env_defaults(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env default must live in .config/env/tools/.env.tools.example, not inline in'
        in issue
        and 'tools/sample/scripts/run_sample.sh:1' in issue
        and issue.endswith(': A')
        for issue in issues
    )


def test_check_tools_shell_env_defaults_ignores_internal_runtime_aliases(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('A=1\n', encoding='utf-8')

    script_path = tmp_path / 'tools' / 'sample' / 'scripts' / 'run_sample.sh'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('ROOT="${AUTONOMY_REPO_ROOT:-/workspace}"\n', encoding='utf-8')

    issues = check_config_layout._check_tools_shell_env_defaults(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_python_env_defaults_reports_tracked_literal_default(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DI_EFFECT_OPENLINEAGE_URL=http://host\n', encoding='utf-8'
    )

    script_path = tmp_path / 'tools' / 'lineage' / 'scripts' / 'emit_openlineage.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    default_endpoint = _build_tools_env_url('DI_EFFECT_OPENLINEAGE_URL', 5000)
    script_path.write_text(
        "endpoint = get_env('DI_EFFECT_OPENLINEAGE_URL', default={0!r})\n".format(default_endpoint),
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_python_env_defaults(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env default must live in .config/env/tools/.env.tools.example, not inline in'
        in issue
        and 'tools/lineage/scripts/emit_openlineage.py:1' in issue
        and issue.endswith(': DI_EFFECT_OPENLINEAGE_URL')
        for issue in issues
    )


def test_check_tools_python_env_defaults_ignores_dynamic_env_file_fallback(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text('DATA_MAP_HOST=0.0.0.0\n', encoding='utf-8')

    script_path = tmp_path / 'tools' / 'data_map' / 'scripts' / 'run_local.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "host = get_env('DATA_MAP_HOST', default=str(TOOLS_ENV_DEFAULTS.get('DATA_MAP_HOST') or resolve_default_bind_host()))\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_python_env_defaults(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_lineage_runtime_env_contract_reports_missing_alias(tmp_path):
    lineage_dir = tmp_path / 'tools' / 'lineage'
    lineage_dir.mkdir(parents=True, exist_ok=True)
    (lineage_dir / 'marquez.yml').write_text(
        'server:\n  adminConnectors:\n  - type: http\n    port: ${MARQUEZ_ADMIN_PORT}\n',
        encoding='utf-8',
    )
    (lineage_dir / 'docker-compose.marquez.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  marquez:',
                '    environment:',
                '      MARQUEZ_PORT: ${MARQUEZ_PORT}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_lineage_runtime_env_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Lineage runtime env alias missing in tools/lineage/docker-compose.marquez.yml:' in issue
        and 'MARQUEZ_ADMIN_PORT' in issue
        and 'tools/lineage/marquez.yml:4' in issue
        for issue in issues
    )


def test_check_lineage_runtime_env_contract_accepts_alias_mapping(tmp_path):
    lineage_dir = tmp_path / 'tools' / 'lineage'
    lineage_dir.mkdir(parents=True, exist_ok=True)
    (lineage_dir / 'marquez.yml').write_text(
        '\n'.join(
            [
                'server:',
                '  applicationConnectors:',
                '  - type: http',
                '    port: ${MARQUEZ_PORT}',
                'search:',
                '  enabled: ${SEARCH_ENABLED}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (lineage_dir / 'docker-compose.marquez.yml').write_text(
        '\n'.join(
            [
                'services:',
                '  marquez:',
                '    environment:',
                '      MARQUEZ_PORT: ${MARQUEZ_PORT}',
                '      SEARCH_ENABLED: ${SEARCH_ENABLED}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_lineage_runtime_env_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def _write_tools_env_example_with_sections(path, sections):
    lines = [
        '# ==============================================================================',
        '# Tools Environment Example',
        '# ==============================================================================',
        '',
    ]
    for index, title in enumerate(sections, 1):
        lines.extend(
            [
                '# ==============================================================================',
                f'# {title}',
                '# ==============================================================================',
                f'SECTION_{index}=1',
                '',
            ]
        )
    path.write_text('\n'.join(lines).rstrip('\n') + '\n', encoding='utf-8')


def test_check_tools_env_local_pointer_contract_reports_missing_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    first = check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS[0]
    (env_dir / '.env.tools.example').write_text(
        f'{first}={check_config_layout.TOOLS_ENV_LOCAL_REL}\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_local_pointer_contract(tmp_path)  # noqa: SLF001
    assert any('Tools env local pointer key missing' in issue for issue in issues)


def test_check_tools_env_local_pointer_contract_reports_noncanonical_value(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    lines = []
    bad_key = check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS[2]
    for key in check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS:
        value = check_config_layout.TOOLS_ENV_LOCAL_REL
        if key == bad_key:
            value = '.config/env/tools/.env.alt.local'
        lines.append(f'{key}={value}')
    (env_dir / '.env.tools.example').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    issues = check_config_layout._check_tools_env_local_pointer_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env local pointer key must map to .config/env/tools/.env.tools.local' in issue
        and bad_key in issue
        for issue in issues
    )


def test_check_tools_env_local_pointer_contract_accepts_canonical_values(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        f'{key}={check_config_layout.TOOLS_ENV_LOCAL_REL}'
        for key in check_config_layout.TOOLS_ENV_LOCAL_POINTER_KEYS
    ]
    (env_dir / '.env.tools.example').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    issues = check_config_layout._check_tools_env_local_pointer_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_section_order_reports_order_mismatch(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    sections = list(check_config_layout.TOOLS_ENV_SECTION_ORDER)
    first_index = sections.index('Airflow')
    second_index = sections.index('Dagster')
    sections[first_index], sections[second_index] = sections[second_index], sections[first_index]
    _write_tools_env_example_with_sections(env_dir / '.env.tools.example', sections)

    issues = check_config_layout._check_tools_env_section_order(tmp_path)  # noqa: SLF001
    assert any('Tools env section order mismatch' in issue for issue in issues)


def test_check_tools_env_section_order_reports_non_adjacent_dag_sections(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    sections = list(check_config_layout.TOOLS_ENV_SECTION_ORDER)
    airflow_index = sections.index('Airflow')
    sections.insert(airflow_index + 1, 'DAG Bridge Notes')
    _write_tools_env_example_with_sections(env_dir / '.env.tools.example', sections)

    issues = check_config_layout._check_tools_env_section_order(tmp_path)  # noqa: SLF001
    assert any('DAG scheduler sections must stay adjacent' in issue for issue in issues)


def test_check_tools_env_section_order_accepts_canonical_layout(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    _write_tools_env_example_with_sections(
        env_dir / '.env.tools.example',
        check_config_layout.TOOLS_ENV_SECTION_ORDER,
    )

    issues = check_config_layout._check_tools_env_section_order(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_mcp_template_contract_reports_missing_direct_key(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db\n',
        encoding='utf-8',
    )

    mcp_dir = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'pkgdata'
        / 'mcp'
    )
    mcp_dir.mkdir(parents=True, exist_ok=True)
    (mcp_dir / 'mcp.docs.shared.json').write_text(
        '{"mcpServers":{"context7":{"env":{"CONTEXT7_API_KEY":"${CONTEXT7_API_KEY}"}}}}\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_mcp_template_contract(tmp_path)  # noqa: SLF001
    assert any(
        'MCP template env contract missing key' in issue and 'CONTEXT7_API_KEY' in issue
        for issue in issues
    )


def test_check_tools_env_mcp_template_contract_accepts_direct_and_derived_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        '\n'.join(
            (
                'CONTEXT7_API_KEY=__SET_ME__',
                'GITHUB_PERSONAL_ACCESS_TOKEN=__SET_ME__',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db',
                'REDIS_URL=redis://127.0.0.1:6379/0',
                'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db',
                'SKILLS_DIR=skills',
                'YOUTRACK_MCP_URL=http://localhost:8081/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer __SET_ME__',
                'MOTHERDUCK_TOKEN=__SET_ME__',
                'DI_EFFECT_IT_MYSQL_USER=user',
                'DI_EFFECT_IT_MYSQL_PASSWORD=__SET_ME__',
                'DI_EFFECT_IT_DUCKDB_PATH=./var/data/duckdb/warehouse.duckdb',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mcp_dir = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'pkgdata'
        / 'mcp'
    )
    mcp_dir.mkdir(parents=True, exist_ok=True)
    (mcp_dir / 'mcp.contract.json').write_text(
        '\n'.join(
            (
                '{',
                '  "mcpServers": {',
                '    "docs": {"env": {"CONTEXT7_API_KEY": "${CONTEXT7_API_KEY}"}},',
                '    "memory": {"env": {"DATABASE_URL": "${DATABASE_URL}", "REDIS_URL": "${REDIS_URL}", "MEMORY_DB_PATH": "${MEMORY_DB_PATH}"}},',
                '    "skills": {"env": {"SKILLS_DIR": "${SKILLS_DIR}"}},',
                '    "github": {"env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_PERSONAL_ACCESS_TOKEN}"}},',
                '    "youtrack": {"env": {"YOUTRACK_MCP_URL": "${YOUTRACK_MCP_URL}", "YOUTRACK_MCP_AUTH_HEADER": "${YOUTRACK_MCP_AUTH_HEADER}"}},',
                '    "duckdb": {"args": ["${DI_EFFECT_IT_DUCKDB_PATH}"], "env": {"MOTHERDUCK_TOKEN": "${MOTHERDUCK_TOKEN}"}},',
                '    "mysql": {"args": ["${DI_EFFECT_IT_MYSQL_CONNECTION_STRING}"], "env": {"MYSQL_USER": "${DI_EFFECT_IT_MYSQL_USER}", "MYSQL_PASSWORD": "${DI_EFFECT_IT_MYSQL_PASSWORD}"}},',
                '    "mssql": {"env": {"SERVER_NAME": "${DI_EFFECT_IT_MSSQL_SERVER_NAME}"}}',
                '  }',
                '}',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_mcp_template_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_mcp_memory_contract_reports_sqlite_drift(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        '\n'.join(
            (
                'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/other.db',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_mcp_memory_contract(tmp_path)  # noqa: SLF001
    assert any('Tools env MCP memory contract mismatch' in issue for issue in issues)


def test_check_tools_env_mcp_memory_contract_accepts_canonical_sqlite_alignment(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        '\n'.join(
            (
                'MEMORY_DB_PATH=./var/tools/mcp/memory/memory.db',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_mcp_memory_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_integration_env_contract_reports_missing_compose_key(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'integration'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.integration.example').write_text('A=1\n', encoding='utf-8')

    compose_path = tmp_path / 'tools' / 'integration' / 'docker-compose.integration.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  db:',
                '    environment:',
                '      A: ${A}',
                '      B: ${B:-2}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Integration env contract missing key in .config/env/integration/.env.integration.example: B'
        in issue
        and 'tools/integration/docker-compose.integration.yml:5' in issue
        for issue in issues
    )


def test_check_integration_env_contract_accepts_declared_compose_keys(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'integration'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.integration.example').write_text('A=1\nB=2\n', encoding='utf-8')

    compose_path = tmp_path / 'tools' / 'integration' / 'docker-compose.integration.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  db:',
                '    environment:',
                '      A: ${A}',
                '      B: ${B:-2}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_compose_published_host_ports_reports_numeric_literal(tmp_path):
    compose_path = tmp_path / 'tools' / 'bi' / 'docker-compose.metabase.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  metabase:',
                '    ports:',
                '    - 3002:3000',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_compose_published_host_ports(tmp_path)  # noqa: SLF001
    joined = '\n'.join(issues)
    assert (
        'Compose published host port must be env-governed via .config/env/tools/.env.tools.example'
        in joined
    )
    assert 'tools/bi/docker-compose.metabase.yml:4' in joined


def test_check_compose_published_host_ports_accepts_env_reference(tmp_path):
    compose_path = tmp_path / 'tools' / 'bi' / 'docker-compose.metabase.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '\n'.join(
            [
                'services:',
                '  metabase:',
                '    ports:',
                '    - ${METABASE_HOST_PORT}:3000',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_compose_published_host_ports(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_endpoint_port_alignment_reports_url_port_drift(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    airflow_drift = _build_tools_env_url('AIRFLOW_API_BASE_URL', 8080)
    env_path.write_text(
        '\n'.join(
            [
                'AIRFLOW_API_BASE_URL={0}'.format(airflow_drift),
                'AIRFLOW_HOST_PORT=8084',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_endpoint_port_alignment(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env endpoint contract mismatch in .config/env/tools/.env.tools.example: '
        'AIRFLOW_API_BASE_URL -> localhost:8080'
        in issue
        and 'expected localhost:8084 from AIRFLOW_HOST_PORT' in issue
        for issue in issues
    )


def test_check_tools_env_endpoint_port_alignment_accepts_canonical_values(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    airflow_url = _build_tools_env_url('AIRFLOW_API_BASE_URL', 8084)
    prefect_url = _build_tools_env_url('PREFECT_UI_URL', 4200)
    openlineage_url = _build_tools_env_url('DI_EFFECT_OPENLINEAGE_URL', 5000)
    youtrack_url = _build_tools_env_url('YOUTRACK_MCP_URL', 8081)
    env_path.write_text(
        '\n'.join(
            [
                'AIRFLOW_API_BASE_URL={0}'.format(airflow_url),
                'AIRFLOW_HOST_PORT=8084',
                'PREFECT_UI_URL={0}'.format(prefect_url),
                'PREFECT_SERVER_PORT=4200',
                'MARQUEZ_API_HOST_PORT=5000',
                'DI_EFFECT_OPENLINEAGE_URL={0}'.format(openlineage_url),
                'DI_EFFECT_YOUTRACK_PORT=8081',
                'YOUTRACK_MCP_URL={0}'.format(youtrack_url),
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_endpoint_port_alignment(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_tools_env_datahub_kafka_contract_reports_host_port_drift(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DATAHUB_KAFKA_INTERNAL_PORT=29092',
                'DATAHUB_KAFKA_BROKER_PORT=9092',
                'DATAHUB_KAFKA_BROKER_HOST_PORT=9093',
                'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092',
                'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://localhost:9092',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_datahub_kafka_contract(tmp_path)  # noqa: SLF001
    assert any(
        'Tools env DataHub Kafka contract mismatch' in issue
        and 'DATAHUB_KAFKA_ADVERTISED_LISTENERS must advertise localhost:9093' in issue
        for issue in issues
    )


def test_check_tools_env_datahub_kafka_contract_reports_collapsed_port_roles(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DATAHUB_KAFKA_INTERNAL_PORT=29092',
                'DATAHUB_KAFKA_BROKER_PORT=9093',
                'DATAHUB_KAFKA_BROKER_HOST_PORT=9093',
                'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092',
                'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://localhost:9093',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_datahub_kafka_contract(tmp_path)  # noqa: SLF001
    assert any(
        'DATAHUB_KAFKA_BROKER_PORT and DATAHUB_KAFKA_BROKER_HOST_PORT should represent distinct'
        in issue
        for issue in issues
    )


def test_check_tools_env_datahub_kafka_contract_accepts_canonical_values(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DATAHUB_KAFKA_INTERNAL_PORT=29092',
                'DATAHUB_KAFKA_BROKER_PORT=9092',
                'DATAHUB_KAFKA_BROKER_HOST_PORT=9093',
                'DATAHUB_KAFKA_BOOTSTRAP_SERVER=broker:29092',
                'DATAHUB_KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://broker:29092,PLAINTEXT_HOST://localhost:9093',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_tools_env_datahub_kafka_contract(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_integration_env_endpoint_port_alignment_reports_drift(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_REDIS_PORT=6380',
                'DI_EFFECT_IT_REDIS_URL=redis://localhost:6379/0',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_endpoint_port_alignment(  # noqa: SLF001
        tmp_path
    )
    assert any(
        'Integration env endpoint contract mismatch in .config/env/integration/.env.integration.example: '
        'DI_EFFECT_IT_REDIS_URL -> localhost:6379/0'
        in issue
        and 'expected localhost:6380/0 from DI_EFFECT_IT_REDIS_PORT' in issue
        for issue in issues
    )


def test_check_integration_env_endpoint_port_alignment_accepts_canonical_values(tmp_path):
    env_path = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_POSTGRES_PORT=5432',
                'DI_EFFECT_IT_POSTGRES_DSN=postgres://user:password@localhost:5432/db',
                'DI_EFFECT_IT_MSSQL_PORT=1433',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=localhost,1433;Database=db;UID=user;PWD=__SET_ME__',
                'DI_EFFECT_IT_REDIS_PORT=6379',
                'DI_EFFECT_IT_REDIS_URL=redis://localhost:6379/0',
                'DI_EFFECT_IT_KAFKA_PORT=9092',
                'DI_EFFECT_IT_KAFKA_BOOTSTRAP=localhost:9092',
                'DI_EFFECT_IT_RABBITMQ_PORT=5672',
                'DI_EFFECT_IT_RABBITMQ_URL=amqp://user:password@localhost:5672',
                'DI_EFFECT_IT_DOLPHINDB_PORT=8848',
                'DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_integration_env_endpoint_port_alignment(  # noqa: SLF001
        tmp_path
    )
    assert issues == []


def test_check_shared_integration_env_alignment_reports_unexpected_mismatch(tmp_path):
    tools_env = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    integration_env = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    tools_env.parent.mkdir(parents=True, exist_ok=True)
    integration_env.parent.mkdir(parents=True, exist_ok=True)
    tools_env.write_text('DI_EFFECT_IT_MYSQL_PORT=3307\n', encoding='utf-8')
    integration_env.write_text('DI_EFFECT_IT_MYSQL_PORT=3306\n', encoding='utf-8')

    issues = check_config_layout._check_shared_integration_env_alignment(tmp_path)  # noqa: SLF001
    assert any(
        'Shared integration env key mismatch between .config/env/integration/.env.integration.example and .config/env/tools/.env.tools.example: DI_EFFECT_IT_MYSQL_PORT'
        in issue
        for issue in issues
    )


def test_check_shared_integration_env_alignment_accepts_documented_network_variants(tmp_path):
    tools_env = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    integration_env = tmp_path / '.config' / 'env' / 'integration' / '.env.integration.example'
    tools_env.parent.mkdir(parents=True, exist_ok=True)
    integration_env.parent.mkdir(parents=True, exist_ok=True)
    tools_env.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_POSTGRES_DSN=postgres://user:password@postgres:5432/db',
                'DI_EFFECT_IT_MYSQL_HOST=mysql',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=mssql,1433;Database=db;UID=user;PWD=__SET_ME__',
                'DI_EFFECT_IT_REDIS_URL=redis://redis:6379/0',
                'DI_EFFECT_IT_KAFKA_BOOTSTRAP=kafka:9092',
                'DI_EFFECT_IT_RABBITMQ_URL=amqp://user:password@rabbitmq:5672',
                'DI_EFFECT_IT_DOLPHINDB_URL=dolphindb:8848',
                'DI_EFFECT_IT_MYSQL_PORT=3306',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    integration_env.write_text(
        '\n'.join(
            [
                'DI_EFFECT_IT_POSTGRES_DSN=postgres://user:password@localhost:5432/db',
                'DI_EFFECT_IT_MYSQL_HOST=localhost',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=localhost,1433;Database=db;UID=user;PWD=__SET_ME__',
                'DI_EFFECT_IT_REDIS_URL=redis://localhost:6379/0',
                'DI_EFFECT_IT_KAFKA_BOOTSTRAP=localhost:9092',
                'DI_EFFECT_IT_RABBITMQ_URL=amqp://user:password@localhost:5672',
                'DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848',
                'DI_EFFECT_IT_MYSQL_PORT=3306',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_shared_integration_env_alignment(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_runtime_env_reports_deprecated_key_prefix(tmp_path):
    env_dir = tmp_path / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / '.env.tools.example').write_text(
        'DI_EFFECT_WORK_TRACKING_OPS_SOURCE_PROVIDER=youtrack\n',
        encoding='utf-8',
    )

    issues = check_config_layout._check_runtime_env(tmp_path)  # noqa: SLF001
    assert any('deprecated key prefix "DI_EFFECT_WORK_TRACKING_OPS_"' in issue for issue in issues)
