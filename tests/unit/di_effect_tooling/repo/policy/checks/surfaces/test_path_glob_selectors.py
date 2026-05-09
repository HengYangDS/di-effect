"""Tests for path-glob selector policy helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.paths.glob_selectors as module

# ============================================================================
# Test Data
# ============================================================================

SELECTOR_PATH = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/demo.py'
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_missing_selector_surface(tmp_path: Path) -> None:
    issues = module.collect_path_glob_selector_issues(
        tmp_path,
        selector_surface_paths=(SELECTOR_PATH,),
        allowed_native_fnmatch_paths=(),
        native_fnmatch_scan_roots=(),
    )

    assert issues == [f'missing selector surface: {SELECTOR_PATH}']


def test_collect_issues_flags_selector_surface_without_shared_runtime(tmp_path: Path) -> None:
    target = tmp_path / SELECTOR_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('import fnmatch\nvalue = fnmatch.fnmatch(name, pattern)\n', encoding='utf-8')

    issues = module.collect_path_glob_selector_issues(
        tmp_path,
        selector_surface_paths=(SELECTOR_PATH,),
        allowed_native_fnmatch_paths=(),
        native_fnmatch_scan_roots=(),
    )

    assert issues == [
        f'selector surface still uses native fnmatch: {SELECTOR_PATH}',
        f'selector surface missing shared path-glob runtime import: {SELECTOR_PATH}',
    ]


def test_collect_issues_flags_unapproved_and_stale_native_fnmatch_entries(tmp_path: Path) -> None:
    scan_root = tmp_path / 'scan'
    scan_root.mkdir(parents=True, exist_ok=True)
    (scan_root / 'unexpected.py').write_text('from fnmatch import fnmatch\n', encoding='utf-8')
    (scan_root / 'stale.py').write_text('value = 1\n', encoding='utf-8')

    issues = module.collect_path_glob_selector_issues(
        tmp_path,
        selector_surface_paths=(),
        allowed_native_fnmatch_paths=('scan/stale.py',),
        native_fnmatch_scan_roots=('scan',),
    )

    assert issues == [
        'native fnmatch used outside allowlist: scan/unexpected.py',
        'stale native fnmatch allowlist entry: scan/stale.py',
    ]


def test_collect_issues_reports_missing_allowlisted_native_fnmatch_path(tmp_path: Path) -> None:
    issues = module.collect_path_glob_selector_issues(
        tmp_path,
        selector_surface_paths=(),
        allowed_native_fnmatch_paths=('scan/missing.py',),
        native_fnmatch_scan_roots=('scan',),
    )

    assert issues == ['allowlisted native fnmatch path not found: scan/missing.py']


def test_collect_issues_accepts_clean_selector_and_allowlist_state(tmp_path: Path) -> None:
    selector = tmp_path / SELECTOR_PATH
    selector.parent.mkdir(parents=True, exist_ok=True)
    selector.write_text(
        'from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob\n',
        encoding='utf-8',
    )
    scan_root = tmp_path / 'scan'
    scan_root.mkdir(parents=True, exist_ok=True)
    (scan_root / 'allowed.py').write_text('import fnmatch\n', encoding='utf-8')

    issues = module.collect_path_glob_selector_issues(
        tmp_path,
        selector_surface_paths=(SELECTOR_PATH,),
        allowed_native_fnmatch_paths=('scan/allowed.py',),
        native_fnmatch_scan_roots=('scan',),
    )

    assert issues == []
