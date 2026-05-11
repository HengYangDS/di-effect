"""Tests for changed-scope reader access issue collection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.scope.access as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

_GIT_DEMO_PATH = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py')
_CONTROL_PLANE_DEMO_PATH = Path('packages/demo.py')

# ============================================================================
# Private Helpers
# ============================================================================


def _configure_state(
    monkeypatch: pytest.MonkeyPatch,  # noqa: ANN001
    *,
    git_reader_allowed_paths: object = frozenset(),
    control_plane_reader_allowed_paths: object = frozenset(),
    fail_on_stale_allowlist: object = False,
) -> None:
    git_reader_tokens = frozenset({'git_changed_files', 'git_diff_files'})
    control_plane_reader_tokens = frozenset(
        {'load_changed_scope_paths', 'load_frontloaded_changed_scope_paths'}
    )
    monkeypatch.setattr(
        module,
        '_load_module_state',
        lambda: TestNamespace(
            check_hint='demo hint',
            scope_roots=(Path('packages'),),
            supported_suffixes=('.py',),
            git_reader_allowed_paths=frozenset(git_reader_allowed_paths),
            control_plane_reader_allowed_paths=frozenset(control_plane_reader_allowed_paths),
            allowed_paths=frozenset(
                (*git_reader_allowed_paths, *control_plane_reader_allowed_paths)
            ),
            git_reader_tokens=git_reader_tokens,
            control_plane_reader_tokens=control_plane_reader_tokens,
            fail_on_stale_allowlist=fail_on_stale_allowlist,
            scannable_hint_tokens=tuple(sorted(git_reader_tokens | control_plane_reader_tokens)),
        ),
    )


_clear_allowlists = _configure_state

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_forbidden_git_reader_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _GIT_DEMO_PATH,
        'from di_effect_tooling.git.commands.changes import git_changed_files\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches changed-scope git scope reader symbol import '
        '`git_changed_files`'
    ]


def test_collect_issues_flags_forbidden_control_plane_reader_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _CONTROL_PLANE_DEMO_PATH,
        'from di_effect_tooling.process.changed_scope import load_changed_scope_paths\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == [
        'packages/demo.py:1 touches changed-scope control-plane scope reader symbol import '
        '`load_changed_scope_paths`'
    ]


def test_collect_issues_skips_allowlisted_git_reader_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _GIT_DEMO_PATH,
        'from di_effect_tooling.git.commands.changes import git_changed_files\n',
    )
    _configure_state(
        monkeypatch,
        git_reader_allowed_paths=frozenset({_GIT_DEMO_PATH.as_posix()}),
    )

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_skips_allowlisted_control_plane_reader_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _CONTROL_PLANE_DEMO_PATH,
        'from di_effect_tooling.process.changed_scope import load_frontloaded_changed_scope_paths\n',
    )
    _configure_state(
        monkeypatch,
        control_plane_reader_allowed_paths=frozenset({_CONTROL_PLANE_DEMO_PATH.as_posix()}),
    )

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_reports_stale_allowlist_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _GIT_DEMO_PATH,
        'def run() -> None:\n    return None\n',
    )
    _configure_state(
        monkeypatch,
        git_reader_allowed_paths=frozenset({_GIT_DEMO_PATH.as_posix()}),
        fail_on_stale_allowlist=True,
    )

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == [
        'allowlisted path no longer references changed-scope reader tokens: packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
    ]


def test_collect_issues_reports_missing_allowlist_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure_state(
        monkeypatch,
        git_reader_allowed_paths=frozenset(
            {'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing.py'}
        ),
        fail_on_stale_allowlist=True,
    )

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == [
        'allowlisted path not found: packages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing.py'
    ]


def test_collect_issues_skips_parse_without_reader_token_hint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _GIT_DEMO_PATH,
        'def run() -> None:\n    return None\n',
    )
    _clear_allowlists(monkeypatch)

    monkeypatch.setattr(
        module,
        '_collect_references',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError(
                '_collect_references should not run without changed-scope reader token hints'
            )
        ),
    )

    issues = module.collect_changed_scope_access_issues(tmp_path)

    assert issues == []
