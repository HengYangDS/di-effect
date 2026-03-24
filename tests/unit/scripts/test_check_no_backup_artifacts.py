"""Tests for scripts.checks.check_no_backup_artifacts."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_no_backup_artifacts as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_backup_patterns_and_runtime_residue():
    issues = module._collect_issues(  # noqa: SLF001
        [
            'scripts/run/policy/changes.py.bak_before_patch',
            'packages/mod/src/__pycache__/core.cpython-312.pyc',
            'docs/readme.md',
        ]
    )
    assert any('backup artifact' in item for item in issues)
    assert any('runtime residue' in item for item in issues)


def test_collect_issues_accepts_clean_paths():
    issues = module._collect_issues(  # noqa: SLF001
        [
            'scripts/run/run_policy.py',
            'docs/planning/cutover/co-005-unattended-execution-full-roadmap.md',
        ]
    )
    assert issues == []
