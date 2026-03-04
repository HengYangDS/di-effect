"""Tests for scripts.checks.check_cross_platform_compat."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.checks import check_cross_platform_compat

# ============================================================================
# Tests
# ============================================================================


def test_collect_file_issues_flags_ci_shell_template(tmp_path: Path):
    path = tmp_path / '.config' / 'ci' / 'makefile-ci.sh.template'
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
        '- makefile-ci.sh.template\n'
    )
    updated, count = check_cross_platform_compat._apply_safe_fixes(original)  # noqa: SLF001
    assert count >= 4
    assert 'python -m scripts.run.run_ci_pipeline --mode full' in updated
    assert '.githooks/_cleanup_branches.py' in updated
    assert 'justfile-ci.py.template' in updated


def test_collect_issues_allows_historical_legacy_literals_in_changes(tmp_path: Path):
    changes_note = tmp_path / 'changes' / 'note.md'
    changes_note.parent.mkdir(parents=True, exist_ok=True)
    changes_note.write_text('legacy makefile-ci.sh.template mention\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_file_issues_allows_checker_self_reference(tmp_path: Path):
    checker = tmp_path / 'scripts' / 'checks' / 'check_cross_platform_compat.py'
    checker.parent.mkdir(parents=True, exist_ok=True)
    checker.write_text('legacy makefile-ci.sh.template mention\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(checker, tmp_path)  # noqa: SLF001
    assert issues == []


def test_load_rules_uses_config_overrides(tmp_path: Path):
    config_path = tmp_path / '.config' / 'ci' / 'cross-platform-compat.toml'
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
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

    rules = check_cross_platform_compat._load_rules(tmp_path)  # noqa: SLF001
    assert rules['legacy_literal_fixes'] == (('legacy.sh', 'modern.py'),)
    assert rules['legacy_allow_exact_paths'] == ('custom/path.txt',)


def test_parse_args_accepts_report_path():
    apply_fixes, report_path = check_cross_platform_compat._parse_args(  # noqa: SLF001
        ['--fix', '--report-path', 'var/reports/compliance/cross-platform.json']
    )
    assert apply_fixes is True
    assert report_path == 'var/reports/compliance/cross-platform.json'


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
