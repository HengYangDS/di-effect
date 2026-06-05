"""Tests for `.githooks` execution-surface private-access issue collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access as module
from tests._factories import write_text_fixture
from tests._githooks import PRE_COMMIT_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT
from tests._githooks import PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH
from tests._githooks import PREPARE_COMMIT_MSG_ENTRYPOINT_PATH

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_scans_extensionless_githook_entrypoint_for_private_access(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from _hook.repo.surfaces.settings import load_repo_hook_settings_module\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert issues == [
        f'forbidden_private_access:{PRE_COMMIT_ENTRYPOINT_TEXT}|_hook.repo.surfaces.settings'
    ]


def test_collect_issues_ignores_extensionless_githook_entrypoint_without_python_shebang(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        'from _hook.repo.surfaces.settings import load_repo_hook_settings_module\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_allows_canonical_extensionless_githook_bootstrap(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\nimport _hook.repo.loading as repo_loading\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_scopes_to_requested_githook_entrypoint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from _hook.repo.surfaces.settings import load_repo_hook_settings_module\n',
    )
    write_text_fixture(
        tmp_path / PREPARE_COMMIT_MSG_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from _prepare_commit_msg.entrypoint import run_prepare_commit_msg_guard\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(
        tmp_path, [PRE_COMMIT_ENTRYPOINT_PATH]
    )

    assert issues == [
        f'forbidden_private_access:{PRE_COMMIT_ENTRYPOINT_TEXT}|_hook.repo.surfaces.settings'
    ]


def test_collect_issues_ignores_private_githook_runtime_entrypoint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH,
        'import _pre_commit.entrypoint\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(
        tmp_path,
        [PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH],
    )

    assert issues == []
