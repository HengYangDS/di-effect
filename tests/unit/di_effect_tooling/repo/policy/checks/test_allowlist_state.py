"""Tests for shared allowlist-state helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.allowlist_state as module

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str = 'value = 1\n') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_existing_allowlist_entries_reports_missing_paths(tmp_path: Path) -> None:
    _write(tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py')

    existing, issues = module.collect_existing_allowlist_entries(
        tmp_path,
        (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:run',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing.py:run',
        ),
        resolve_entry_path=lambda entry: entry.split(':', 1)[0],
        missing_issue=lambda entry: f'missing:{entry}',
    )

    assert existing == frozenset(
        {'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:run'}
    )
    assert issues == [
        'missing:packages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing.py:run'
    ]


def test_collect_stale_allowlist_issues_honors_scope_paths() -> None:
    issues = module.collect_stale_allowlist_issues(
        (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha.py|di_effect_tooling.repo.commands.beta._internal',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/gamma.py|di_effect_tooling.repo.commands.delta._internal',
        ),
        observed_entries=(),
        fail_on_stale_allowlist=True,
        resolve_entry_path=lambda entry: entry.split('|', 1)[0],
        stale_issue=lambda entry: f'stale:{entry}',
        scope_paths=('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha.py',),
    )

    assert issues == [
        'stale:packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha.py|di_effect_tooling.repo.commands.beta._internal'
    ]
