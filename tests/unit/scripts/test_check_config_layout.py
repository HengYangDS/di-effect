"""Tests for scripts.checks.check_config_layout."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_config_layout

# ============================================================================
# Tests
# ============================================================================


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


def test_check_tooling_repo_registries_accepts_valid_files(tmp_path):
    repo_dir = tmp_path / '.config' / 'tooling' / 'repo'
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / 'section_governance.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
    (repo_dir / 'format_selection.toml').write_text('[meta]\nversion = 1\n', encoding='utf-8')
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


def test_main_reuses_single_literal_scan_for_runtime_and_artifact_checks(monkeypatch, tmp_path):
    script_path = tmp_path / 'scripts' / 'sample.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        '\n'.join(
            [
                "ENV_FILE = '.config/env/tools/.env.tools.local'",
                "OUTPUT = 'var/artifacts/work_tracking/demo.json'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    read_calls = []
    messages = []

    def _capture_read(path, *, encoding='utf-8-sig', errors='replace'):
        read_calls.append(path.relative_to(tmp_path).as_posix())
        return path.read_text(encoding='utf-8')

    monkeypatch.setattr(check_config_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_config_layout,
        '_resolve_changed_scope',
        lambda _root: {'scripts/sample.py'},
    )
    monkeypatch.setattr(check_config_layout, 'read_text', _capture_read)
    monkeypatch.setattr(check_config_layout, 'emit_line', messages.append)

    exit_code = check_config_layout.main()

    assert exit_code == 1
    assert read_calls == ['scripts/sample.py']
    assert any(
        'Runtime env path literal should use di_effect_tooling.repo.env constants' in item
        for item in messages
    )
    assert any(
        'Work-tracking artifact path literal should use di_effect_tooling.repo.work_tracking_defaults constants'
        in item
        for item in messages
    )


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
