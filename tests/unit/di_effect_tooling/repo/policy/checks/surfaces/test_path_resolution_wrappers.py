"""Tests for path-resolution wrapper issue collection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.paths.resolution_wrappers as module
from tests._factories import write_text_fixture

# ============================================================================
# Test Data
# ============================================================================

WRAPPER_PATH = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/sample.py'
)
WRAPPER_ID = f'{WRAPPER_PATH}:_resolve_path'

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_passthrough_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / WRAPPER_PATH,
        (
            'from di_effect_tooling.repo.paths.resolution import resolve_repo_path\n\n'
            'def _resolve_path(root, value):\n'
            '    return resolve_repo_path(root, value)\n'
        ),
    )
    monkeypatch.setattr(module, 'SCOPE_ROOTS', ('packages',))
    monkeypatch.setattr(module, 'ALLOWED_WRAPPERS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module.collect_path_resolution_wrapper_issues(tmp_path)
    assert f'redundant_path_wrapper:{WRAPPER_ID}' in issues


def test_collect_issues_skips_non_passthrough_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / WRAPPER_PATH,
        (
            'from di_effect_tooling.repo.paths.resolution import resolve_repo_path\n\n'
            'def _resolve_path(root, value):\n'
            '    token = str(value).strip()\n'
            '    return resolve_repo_path(root, token)\n'
        ),
    )
    monkeypatch.setattr(module, 'SCOPE_ROOTS', ('packages',))
    monkeypatch.setattr(module, 'ALLOWED_WRAPPERS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module.collect_path_resolution_wrapper_issues(tmp_path)
    assert issues == []


def test_collect_issues_reports_stale_allowlist_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / WRAPPER_PATH,
        'def keep() -> None:\n    return None\n',
    )
    monkeypatch.setattr(module, 'SCOPE_ROOTS', ('packages',))
    monkeypatch.setattr(
        module,
        'ALLOWED_WRAPPERS',
        frozenset({WRAPPER_ID}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)
    issues = module.collect_path_resolution_wrapper_issues(tmp_path)
    assert f'stale_allowlist_wrapper:{WRAPPER_ID}' in issues


def test_collect_issues_reports_missing_allowlist_wrapper_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'ALLOWED_WRAPPERS',
        frozenset({WRAPPER_ID}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)

    issues = module.collect_path_resolution_wrapper_issues(tmp_path)

    assert issues == [f'missing_allowlist_wrapper_path:{WRAPPER_ID}']


def test_collect_issues_skips_parse_without_resolver_hint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / WRAPPER_PATH,
        'def _resolve_path(root, value):\n    return value\n',
    )
    monkeypatch.setattr(module, 'SCOPE_ROOTS', ('packages',))
    monkeypatch.setattr(module, 'ALLOWED_WRAPPERS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run without resolver-name hints')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    issues = module.collect_path_resolution_wrapper_issues(tmp_path)

    assert issues == []
