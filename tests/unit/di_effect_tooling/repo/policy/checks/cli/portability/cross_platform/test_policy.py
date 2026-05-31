"""Tests for di_effect_tooling.repo.policy.checks.cli.portability.cross_platform."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections.abc import Sequence
from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope as changed_lifecycle_module
import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.policy.checks.cli.portability.cross_platform as check_cross_platform_portability
import di_effect_tooling.repo.python_portability.cross_platform as cross_platform_portability_policy
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from tests._factories import capture_write_text_path
from tests._json import load_json_mapping_file
from tests._policy_check_cli_reporting_support import capture_lines
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _internal_package_index_url(host: str) -> str:
    """Build one private package-index URL without storing the full literal inline."""
    return f'http://{host}/simple/'


def _args(
    *,
    apply_fixes: bool,
    report_path: str,
    changed_only: bool = False,
    base: str | None = None,
    head: str | None = None,
    paths: Sequence[str] = (),
) -> ChangedScopeCliArgs:
    return ChangedScopeCliArgs(
        values={
            'apply_fixes': apply_fixes,
            'report_path': report_path,
        },
        changed_only=changed_only,
        base=base,
        head=head,
        paths=paths,
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_file_issues_flags_ci_shell_template(tmp_path: Path) -> None:
    path = tmp_path / '.config' / 'ci' / 'ci-entrypoint.sh.template'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/usr/bin/env bash\nset -euo pipefail\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('shell entrypoint template' in issue for issue in issues)
    assert any('bash/shebang' in issue for issue in issues)


def test_collect_file_issues_flags_platform_agnostic_ci_alias_only_claim(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / 'CONTRIBUTING.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('- Full local CI-equivalent gate: `just ci`\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('platform-agnostic wording' in issue for issue in issues)


def test_collect_file_issues_flags_machine_specific_absolute_paths(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / 'MIGRATION.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect'
    path.write_text(f'Local checkout path: {windows_path}\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('machine-specific absolute path' in issue for issue in issues)


def test_collect_file_issues_flags_environment_specific_service_reference(tmp_path: Path) -> None:
    path = tmp_path / 'README.md'
    path.write_text(
        'pip install --index-url {} di-effect-core==0.3.0\n'.format(
            _internal_package_index_url('pypi.internal.cfi')
        ),
        encoding='utf-8',
    )

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('environment-specific service endpoint' in issue for issue in issues)


def test_collect_file_issues_allows_absolute_path_tokens_in_policy_source(tmp_path: Path) -> None:
    path = tmp_path / '.config' / 'ci' / 'policies' / 'cross-platform-portability.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect'
    write_toml_mapping_text_file(path, f'demo = "{windows_path}"\n')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert not any('machine-specific absolute path' in issue for issue in issues)


def test_collect_issues_ignores_generated_prefixes(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / '_build' / '_sources' / 'operations/blueprint' / 'note.md.txt'
    path.parent.mkdir(parents=True, exist_ok=True)
    windows_path = 'C:/' + 'Users/alice/projects/di-effect'
    path.write_text(f'Generated note contains: {windows_path}\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_issues(  # noqa: SLF001
        tmp_path,
        candidates=[path],
    )
    assert issues == []


@pytest.mark.parametrize(
    'root_name',
    ['.ai', '.junie', '.claude', '.codex', '.vscode', '.idea', '.history'],
)
def test_collect_issues_ignores_host_local_projection_roots(
    tmp_path: Path,
    root_name: str,
) -> None:
    path = tmp_path / root_name / 'mcp' / 'mcp.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    user_path = '/Users/alice/projects/di-effect/.venv/bin/mcp-server'
    path.write_text(f'{{"command": "{user_path}"}}\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_issues(  # noqa: SLF001
        tmp_path,
        candidates=[path],
    )
    assert issues == []


def test_collect_issues_keeps_tracked_mcp_payloads_in_scope(tmp_path: Path) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'pkgdata'
        / 'mcp'
        / 'mcp.json'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    user_path = '/Users/alice/projects/di-effect/.venv/bin/mcp-server'
    path.write_text(f'{{"command": "{user_path}"}}\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_issues(  # noqa: SLF001
        tmp_path,
        candidates=[path],
    )
    assert any('machine-specific absolute path' in issue for issue in issues)


def test_collect_file_issues_requires_dual_platform_gitleaks_hints(tmp_path: Path) -> None:
    path = tmp_path / check_cross_platform_portability.DEFAULT_RULES['gitleaks_hints_rel_path']  # noqa: SLF001
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("emit_line('Linux/macOS (bash):')\n", encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('gitleaks install hints' in issue for issue in issues)


def test_collect_file_issues_checks_justfile_ci_delegate(tmp_path: Path) -> None:
    path = tmp_path / 'justfile'
    path.write_text('ci:\n\tpython -m di_effect_cli.doctor test run\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('justfile missing required CI delegate token' in issue for issue in issues)


def test_apply_safe_fixes_updates_known_cross_platform_drift() -> None:
    original = (
        '- Local platform-agnostic baseline gate: `just ci`.\n'
        '| Full local gate    | `just ci` | note |\n'
    )
    updated, count = check_cross_platform_portability._apply_safe_fixes(original)  # noqa: SLF001
    assert count == 2
    assert 'di-effect ci pipeline --mode full' in updated


def test_load_rules_uses_policy_overrides(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'cross-platform-portability.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[retired_literals]',
                'fix_pairs = [["retired.sh", "modern.py"]]',
                'allow_exact_paths = ["custom/path.txt"]',
                '[content]',
                'justfile_required_tokens = ["di-effect ci pipeline --mode full"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_CROSS_PLATFORM_PORTABILITY_POLICY_PATH', str(policy_path))
    policy_module = importlib.reload(cross_platform_portability_policy)
    module = importlib.reload(check_cross_platform_portability)
    try:
        rules = module._load_rules(tmp_path)  # noqa: SLF001
        assert rules['retired_literal_fixes'] == (('retired.sh', 'modern.py'),)
        assert rules['retired_literal_allow_exact_paths'] == ('custom/path.txt',)
    finally:
        monkeypatch.delenv('DI_EFFECT_CROSS_PLATFORM_PORTABILITY_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
        importlib.reload(module)


def test_main_declares_cross_platform_options_to_changed_scope_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    def _fake_runner(title: object, argv: object, **kwargs: object) -> int:  # noqa: ANN001
        captured['title'] = title
        captured['argv'] = argv
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(changed_lifecycle_module, 'run_changed_scope_check_cli', _fake_runner)

    exit_code = check_cross_platform_portability.main(
        ['--fix', '--report-path', 'var/reports/compliance/cross-platform.json']
    )

    assert exit_code == 0
    assert captured['title'] == 'Cross-platform portability'
    assert captured['argv'] == [
        '--fix',
        '--report-path',
        'var/reports/compliance/cross-platform.json',
    ]
    assert captured['flag_options'] == {'--fix': ('apply_fixes', True)}
    assert captured['value_options'] == {'--report-path': 'report_path'}
    assert captured['defaults']['apply_fixes'] is False
    assert captured['defaults']['report_path'] is None


def test_collect_issues_respects_explicit_candidates(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'CONTRIBUTING.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('- Full local CI-equivalent gate: `just ci`\n', encoding='utf-8')

    ignored = tmp_path / 'README.md'
    ignored.write_text('- Full local CI-equivalent gate: `just ci`\n', encoding='utf-8')

    issues = check_cross_platform_portability._collect_issues(  # noqa: SLF001
        tmp_path,
        candidates=[target],
    )
    assert issues
    assert all(issue.startswith('docs/CONTRIBUTING.md:') for issue in issues)


def test_build_report_payload_andwrite_report(tmp_path: Path) -> None:
    payload = check_cross_platform_portability._build_report_payload(  # noqa: SLF001
        root=tmp_path,
        rules=check_cross_platform_portability.DEFAULT_RULES,  # noqa: SLF001
        modified=['docs/CONTRIBUTING.md'],
        issues=['README.md:12 issue'],
    )
    report_path = tmp_path / 'var' / 'reports' / 'compliance' / 'cross-platform.json'
    check_cross_platform_portability._write_report(report_path, payload)  # noqa: SLF001

    stored = load_json_mapping_file(report_path)
    assert stored['issue_count'] == 1
    assert stored['applied_fix_count'] == 1
    assert stored['ok'] is False


def test_apply_fixes_writes_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'docs' / 'CONTRIBUTING.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('retired literal\n', encoding='utf-8')
    captured = {}

    monkeypatch.setattr(
        check_cross_platform_portability,
        '_iter_scan_paths',
        lambda root, **_kwargs: [target],
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_apply_safe_fixes',
        lambda _text, **_kwargs: ('updated\n', 1),
    )

    monkeypatch.setattr(
        check_cross_platform_portability,
        'write_text_path',
        capture_write_text_path(captured),
    )

    modified = check_cross_platform_portability._apply_fixes(  # noqa: SLF001
        tmp_path,
        rules=check_cross_platform_portability.DEFAULT_RULES,  # noqa: SLF001
        candidates=[target],
    )

    assert modified == ['docs/CONTRIBUTING.md']
    assert captured == {
        'path': target,
        'content': 'updated\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }


def test_run_emits_failure_report_when_cross_platform_issues_exist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    args = _args(
        apply_fixes=False,
        report_path='var/reports/compliance/cross-platform.json',
        changed_only=False,
        base=None,
        head=None,
        paths=(),
    )

    monkeypatch.setattr(
        check_cross_platform_portability, '_resolve_scan_candidates', lambda root, args: []
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_collect_issues',
        lambda root, rules, candidates: ['README.md:12 issue'],
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_build_report_payload',
        lambda **kwargs: {'ok': False},
    )
    monkeypatch.setattr(
        check_cross_platform_portability, '_write_report', lambda path, payload: None
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_cross_platform_portability._run(  # noqa: SLF001
        args,
        root=tmp_path,
        rules=check_cross_platform_portability.DEFAULT_RULES,  # noqa: SLF001
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Cross-platform portability',
        rows=[('Report', 'var/reports/compliance/cross-platform.json')],
        issues=['README.md:12 issue'],
        hint='run with --fix to apply known-safe replacements for common drift patterns',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Cross-platform portability'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_cross_platform_scan_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    args = _args(
        apply_fixes=True,
        report_path='var/reports/compliance/cross-platform.json',
        changed_only=False,
        base=None,
        head=None,
        paths=(),
    )

    monkeypatch.setattr(
        check_cross_platform_portability, '_resolve_scan_candidates', lambda root, args: []
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_apply_fixes',
        lambda root, rules, candidates: ['docs/CONTRIBUTING.md'],
    )
    monkeypatch.setattr(
        check_cross_platform_portability, '_collect_issues', lambda root, rules, candidates: []
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_build_report_payload',
        lambda **kwargs: {'ok': True},
    )
    monkeypatch.setattr(
        check_cross_platform_portability, '_write_report', lambda path, payload: None
    )
    exit_code = check_cross_platform_portability._run(  # noqa: SLF001
        args,
        root=tmp_path,
        rules=check_cross_platform_portability.DEFAULT_RULES,  # noqa: SLF001
    )

    assert exit_code == 0
    assert messages == [
        'Cross-platform portability passed: applied safe fixes to 1 file; '
        'report written to var/reports/compliance/cross-platform.json.'
    ]


def test_main_emits_error_when_cross_platform_report_write_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.setattr(check_cross_platform_portability, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_load_rules',
        lambda root: check_cross_platform_portability.DEFAULT_RULES,  # noqa: SLF001
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_run',
        lambda args, root, rules: (_ for _ in ()).throw(OSError('disk full')),
    )

    exit_code = check_cross_platform_portability.main([])

    assert exit_code == 2
    assert messages == ['Cross-platform portability error: disk full.']


def test_main_emits_usage_on_help(monkeypatch: pytest.MonkeyPatch) -> None:
    reports = []

    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    monkeypatch.setattr(
        check_cross_platform_portability,
        '_run',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError),
    )

    assert check_cross_platform_portability.main(['--help']) == 0
    assert reports[0][1]['report_type'] == 'check_usage'
    assert reports[0][1]['report_title'] == 'Cross-platform portability'
