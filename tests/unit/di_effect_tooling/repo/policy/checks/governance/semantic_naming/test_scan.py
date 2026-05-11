"""Tests for semantic naming scan behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.governance.semantic_naming.runtime.scan import (
    collect_semantic_naming_issues,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_semantic_naming_issues_rejects_generic_code_helper_modules(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / 'support.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')

    issues = collect_semantic_naming_issues(
        tmp_path,
        targets=('packages/pkg-demo/src/pkg_demo/support.py',),
    )

    assert issues == [
        (
            'packages/pkg-demo/src/pkg_demo/support.py: forbidden non-semantic shell '
            '"support.py" in file name (generic-code-helper-module)'
        )
    ]


def test_collect_semantic_naming_issues_allows_semantic_role_modules(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'packages' / 'pkg-demo' / 'src' / 'pkg_demo' / 'runtime' / 'commands.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')

    assert (
        collect_semantic_naming_issues(
            tmp_path,
            targets=('packages/pkg-demo/src/pkg_demo/runtime/commands.py',),
        )
        == []
    )
