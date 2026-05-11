"""Tests for shared allowlist-runtime adoption helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.migration.allowlist as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_requires_shared_runtime_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'checks'
        / 'demo.py',
        (
            'def scan() -> None:\n'
            '    issue = "stale_allowlist_wrapper:demo"\n'
            '    collect_existing_allowlist_entries()\n'
            '    collect_stale_allowlist_issues()\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'SOURCE_ROOTS',
        ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks',),
    )
    monkeypatch.setattr(module, 'IGNORED_SOURCE_PATHS', frozenset())

    issues = module.collect_allowlist_runtime_adoption_issues(tmp_path)

    assert issues == [
        'path-keyed allowlist surface missing shared allowlist runtime import: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py'
    ]


def test_collect_issues_requires_shared_runtime_calls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'surfaces'
        / 'demo.py',
        (
            'from di_effect_tooling.repo.policy.checks.allowlist_state import '
            'collect_existing_allowlist_entries\n\n'
            'def scan() -> None:\n'
            '    issue = "missing_allowlist_wrapper_path:demo"\n'
            '    collect_existing_allowlist_entries()\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'SOURCE_ROOTS',
        ('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks',),
    )
    monkeypatch.setattr(module, 'IGNORED_SOURCE_PATHS', frozenset())

    issues = module.collect_allowlist_runtime_adoption_issues(tmp_path)

    assert issues == [
        'path-keyed allowlist surface missing shared allowlist runtime call '
        'collect_stale_allowlist_issues(...): '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/demo.py'
    ]


def test_collect_issues_accepts_shared_runtime_adoption(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'checks'
        / 'demo.py',
        (
            'from di_effect_tooling.repo.policy.checks.allowlist_state import (\n'
            '    collect_existing_allowlist_entries,\n'
            '    collect_stale_allowlist_issues,\n'
            ')\n\n'
            'def scan() -> None:\n'
            '    issue = "allowlisted path not found: demo"\n'
            '    collect_existing_allowlist_entries()\n'
            '    collect_stale_allowlist_issues()\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'SOURCE_ROOTS',
        ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks',),
    )
    monkeypatch.setattr(module, 'IGNORED_SOURCE_PATHS', frozenset())

    assert module.collect_allowlist_runtime_adoption_issues(tmp_path) == []
