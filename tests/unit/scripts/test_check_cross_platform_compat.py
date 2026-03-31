"""Tests for scripts.checks.check_cross_platform_compat."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.repo.cross_platform_compat_policy as cross_platform_compat_policy
from scripts.checks import check_cross_platform_compat

# ============================================================================
# Tests
# ============================================================================


def test_collect_file_issues_flags_ci_shell_template(tmp_path: Path):
    path = tmp_path / '.config' / 'ci' / 'legacy-ci.sh.template'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/usr/bin/env bash\nset -euo pipefail\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('legacy shell template' in issue for issue in issues)
    assert any('bash/shebang' in issue for issue in issues)


def test_collect_file_issues_flags_platform_agnostic_ci_alias_only_claim(tmp_path: Path):
    path = tmp_path / 'docs' / 'CONTRIBUTING.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('- Full local CI-equivalent gate: `just ci`\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('platform-agnostic wording' in issue for issue in issues)


def test_collect_file_issues_flags_machine_specific_absolute_paths(tmp_path: Path):
    path = tmp_path / 'docs' / 'MIGRATION.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect'
    path.write_text(f'Local checkout path: {windows_path}\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('machine-specific absolute path' in issue for issue in issues)


def test_collect_file_issues_flags_environment_specific_service_reference(tmp_path: Path):
    path = tmp_path / 'README.md'
    path.write_text(
        'pip install --index-url http://pypi.internal.cfi/simple/ di-effect-core==0.3.0\n',
        encoding='utf-8',
    )

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_allows_absolute_path_tokens_in_policy_source(tmp_path: Path):
    path = tmp_path / '.config' / 'ci' / 'cross-platform-compat.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect'
    path.write_text(f'demo = "{windows_path}"\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert not any('machine-specific absolute path' in issue for issue in issues)


def test_collect_issues_ignores_generated_prefixes(tmp_path: Path):
    path = tmp_path / 'docs' / '_build' / '_sources' / 'operations/blueprint' / 'note.md.txt'
    path.parent.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect'
    path.write_text(f'Generated note contains: {windows_path}\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_issues(  # noqa: SLF001
        tmp_path,
        candidates=[path],
    )
    assert issues == []


def test_collect_file_issues_requires_dual_platform_gitleaks_hints(tmp_path: Path):
    path = tmp_path / 'scripts' / 'run' / 'run_gitleaks_local.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("emit_line('Linux/macOS (bash):')\n", encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('gitleaks install hints' in issue for issue in issues)


def test_collect_file_issues_checks_justfile_ci_delegate(tmp_path: Path):
    path = tmp_path / 'justfile'
    path.write_text('ci:\n\tpython -m scripts.run.run_tests\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('justfile missing required CI delegate token' in issue for issue in issues)


def test_apply_safe_fixes_updates_known_cross_platform_drift():
    original = (
        '- Local platform-agnostic baseline gate: `just ci`.\n'
        '| Full local gate    | `just ci` | note |\n'
        '- `.githooks/_cleanup-branches.sh`\n'
    )
    updated, count = check_cross_platform_compat._apply_safe_fixes(original)  # noqa: SLF001
    assert count >= 3
    assert 'python -m scripts.run.run_ci_pipeline --mode full' in updated
    assert '.githooks/_cleanup_branches.py' in updated


def test_collect_issues_allows_historical_legacy_literals_in_changes(tmp_path: Path):
    changes_note = tmp_path / 'openspec' / 'changes' / 'note.md'
    changes_note.parent.mkdir(parents=True, exist_ok=True)
    changes_note.write_text('legacy .githooks/_cleanup-branches.sh mention\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_file_issues_allows_checker_self_reference(tmp_path: Path):
    checker = tmp_path / 'scripts' / 'checks' / 'check_cross_platform_compat.py'
    checker.parent.mkdir(parents=True, exist_ok=True)
    checker.write_text('legacy .githooks/_cleanup-branches.sh mention\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(checker, tmp_path)  # noqa: SLF001
    assert issues == []


def test_load_rules_uses_policy_overrides(monkeypatch, tmp_path: Path):
    policy_path = tmp_path / 'cross-platform-compat.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[legacy]',
                'fix_pairs = [["legacy.sh", "modern.py"]]',
                'allow_exact_paths = ["custom/path.txt"]',
                '[content]',
                'justfile_required_tokens = ["python -m scripts.run.run_ci_pipeline --mode full"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setenv('DI_EFFECT_CROSS_PLATFORM_COMPAT_POLICY_PATH', str(policy_path))
    policy_module = importlib.reload(cross_platform_compat_policy)
    module = importlib.reload(check_cross_platform_compat)
    try:
        rules = module._load_rules(tmp_path)  # noqa: SLF001
        assert rules['legacy_literal_fixes'] == (('legacy.sh', 'modern.py'),)
        assert rules['legacy_allow_exact_paths'] == ('custom/path.txt',)
    finally:
        monkeypatch.delenv('DI_EFFECT_CROSS_PLATFORM_COMPAT_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
        importlib.reload(module)


def test_module_avoids_runtime_re_pattern_annotations_for_py36():
    source = Path(check_cross_platform_compat.__file__).read_text(encoding='utf-8')

    assert '-> re.Pattern' not in source
    assert 'from typing import Pattern' in source


def test_parse_args_accepts_report_path():
    parsed = check_cross_platform_compat._parse_args(  # noqa: SLF001
        ['--fix', '--report-path', 'var/reports/compliance/cross-platform.json']
    )
    assert parsed.apply_fixes is True
    assert parsed.report_path == 'var/reports/compliance/cross-platform.json'


def test_parse_args_accepts_changed_only_scope():
    parsed = check_cross_platform_compat._parse_args(  # noqa: SLF001
        ['--changed-only', '--base', 'origin/main', '--head', 'HEAD', 'scripts/checks/demo.py']
    )
    assert parsed.changed_only is True
    assert parsed.base == 'origin/main'
    assert parsed.head == 'HEAD'
    assert parsed.paths == ['scripts/checks/demo.py']


def test_collect_issues_respects_explicit_candidates(tmp_path: Path):
    target = tmp_path / 'docs' / 'CONTRIBUTING.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('- Full local CI-equivalent gate: `just ci`\n', encoding='utf-8')

    ignored = tmp_path / 'README.md'
    ignored.write_text('- Full local CI-equivalent gate: `just ci`\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_issues(  # noqa: SLF001
        tmp_path,
        candidates=[target],
    )
    assert issues
    assert all(issue.startswith('docs/CONTRIBUTING.md:') for issue in issues)


def test_build_report_payload_and_write_report(tmp_path: Path):
    payload = check_cross_platform_compat._build_report_payload(  # noqa: SLF001
        root=tmp_path,
        rules=check_cross_platform_compat.DEFAULT_RULES,  # noqa: SLF001
        modified=['docs/CONTRIBUTING.md'],
        issues=['README.md:12 issue'],
    )
    report_path = tmp_path / 'var' / 'reports' / 'compliance' / 'cross-platform.json'
    check_cross_platform_compat._write_report(report_path, payload)  # noqa: SLF001

    stored = json.loads(report_path.read_text(encoding='utf-8'))
    assert stored['issue_count'] == 1
    assert stored['applied_fix_count'] == 1
    assert stored['ok'] is False


def test_run_emits_failure_report_when_cross_platform_issues_exist(monkeypatch, tmp_path: Path):
    reports = []
    args = SimpleNamespace(
        apply_fixes=False,
        report_path='var/reports/compliance/cross-platform.json',
        changed_only=False,
        base=None,
        head=None,
        paths=[],
    )

    monkeypatch.setattr(
        check_cross_platform_compat, '_resolve_scan_candidates', lambda root, args: []
    )
    monkeypatch.setattr(
        check_cross_platform_compat,
        '_collect_issues',
        lambda root, rules, candidates: ['README.md:12 issue'],
    )
    monkeypatch.setattr(
        check_cross_platform_compat,
        '_build_report_payload',
        lambda **kwargs: {'ok': False},
    )
    monkeypatch.setattr(check_cross_platform_compat, '_write_report', lambda path, payload: None)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_cross_platform_compat._run(  # noqa: SLF001
        args,
        root=tmp_path,
        rules=check_cross_platform_compat.DEFAULT_RULES,  # noqa: SLF001
    )

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Cross-platform compatibility',
                rows=[('Report', 'var/reports/compliance/cross-platform.json')],
                issues=['README.md:12 issue'],
                hint='run with --fix to apply known-safe replacements for common drift patterns',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_cross_platform_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    args = SimpleNamespace(
        apply_fixes=True,
        report_path='var/reports/compliance/cross-platform.json',
        changed_only=False,
        base=None,
        head=None,
        paths=[],
    )

    monkeypatch.setattr(
        check_cross_platform_compat, '_resolve_scan_candidates', lambda root, args: []
    )
    monkeypatch.setattr(
        check_cross_platform_compat,
        '_apply_fixes',
        lambda root, rules, candidates: ['docs/CONTRIBUTING.md'],
    )
    monkeypatch.setattr(
        check_cross_platform_compat, '_collect_issues', lambda root, rules, candidates: []
    )
    monkeypatch.setattr(
        check_cross_platform_compat,
        '_build_report_payload',
        lambda **kwargs: {'ok': True},
    )
    monkeypatch.setattr(check_cross_platform_compat, '_write_report', lambda path, payload: None)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_cross_platform_compat._run(  # noqa: SLF001
        args,
        root=tmp_path,
        rules=check_cross_platform_compat.DEFAULT_RULES,  # noqa: SLF001
    )

    assert exit_code == 0
    assert messages == [
        'Cross-platform compatibility passed: applied safe fixes to 1 file; '
        'report written to var/reports/compliance/cross-platform.json.'
    ]


def test_main_emits_error_when_cross_platform_report_write_fails(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    args = SimpleNamespace(
        apply_fixes=False,
        report_path='var/reports/compliance/cross-platform.json',
        changed_only=False,
        base=None,
        head=None,
        paths=[],
    )

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(check_cross_platform_compat, '_parse_args', lambda argv: args)
    monkeypatch.setattr(check_cross_platform_compat, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_cross_platform_compat,
        '_load_rules',
        lambda root: check_cross_platform_compat.DEFAULT_RULES,  # noqa: SLF001
    )
    monkeypatch.setattr(
        check_cross_platform_compat,
        '_run',
        lambda args, root, rules: (_ for _ in ()).throw(OSError('disk full')),
    )

    exit_code = check_cross_platform_compat.main([])

    assert exit_code == 2
    assert messages == ['Cross-platform compatibility error: disk full.']
