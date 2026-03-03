"""Tests for scripts.checks.check_cross_platform_compat."""

# ============================================================================
# Imports
# ============================================================================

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


def test_collect_file_issues_flags_platform_agnostic_make_claim(tmp_path: Path):
    path = tmp_path / 'docs' / 'CONTRIBUTING.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('- Full local CI-equivalent gate: `make ci`\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('platform-agnostic wording' in issue for issue in issues)


def test_collect_file_issues_requires_dual_platform_gitleaks_hints(tmp_path: Path):
    path = tmp_path / 'scripts' / 'run' / 'run_gitleaks_local.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("emit_line('Linux/macOS (bash):')\n", encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('gitleaks install hints' in issue for issue in issues)


def test_collect_file_issues_checks_makefile_ci_delegate(tmp_path: Path):
    path = tmp_path / 'Makefile'
    path.write_text('ci:\n\tpython -m scripts.run.run_tests\n', encoding='utf-8')

    issues = check_cross_platform_compat._collect_file_issues(path, tmp_path)  # noqa: SLF001
    assert any('ci target must delegate' in issue for issue in issues)
    assert any('ci-fast target must delegate' in issue for issue in issues)


def test_apply_safe_fixes_updates_known_cross_platform_drift():
    original = (
        '- Local platform-agnostic baseline gate: `make ci`.\n'
        '| Full local gate    | `make ci` | note |\n'
        '- `.githooks/_cleanup-branches.sh`\n'
        '- makefile-ci.sh.template\n'
    )
    updated, count = check_cross_platform_compat._apply_safe_fixes(original)  # noqa: SLF001
    assert count >= 4
    assert 'python -m scripts.run.run_ci_pipeline --mode full' in updated
    assert '.githooks/_cleanup_branches.py' in updated
    assert 'makefile-ci.py.template' in updated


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
