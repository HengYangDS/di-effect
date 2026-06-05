"""Tests for `.githooks` support in check_public_private_alias_boundary."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias as module
from tests._factories import write_text_fixture
from tests._githooks import HOOK_REPO_LOADING_MODULE_PATH
from tests._githooks import HOOK_REPO_LOADING_MODULE_TEXT
from tests._githooks import PRE_COMMIT_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT
from tests._githooks import PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_RUNTIME_ENTRYPOINT_TEXT

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_scans_extensionless_githook_entrypoint_with_python_shebang(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from _hook.planning.steps import emit_execution_plan as _emit_execution_plan\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        (
            f'{PRE_COMMIT_ENTRYPOINT_TEXT}:2: avoid aliasing public import '
            '_hook.planning.steps.emit_execution_plan as _emit_execution_plan; import it by its real name '
            'or use a descriptive non-private alias'
        )
    ]


def test_collect_issues_ignores_extensionless_githook_entrypoint_without_python_shebang(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        'from _hook.planning.steps import emit_execution_plan as _emit_execution_plan\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_scans_shared_githook_support_module(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / HOOK_REPO_LOADING_MODULE_PATH,
        'from _hook.repo.loading import ensure_repo_import_paths as _ensure_repo_import_paths\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        (
            f'{HOOK_REPO_LOADING_MODULE_TEXT}:1: avoid aliasing public import '
            '_hook.repo.loading.ensure_repo_import_paths as _ensure_repo_import_paths; import it '
            'by its real name '
            'or use a descriptive non-private alias'
        )
    ]


def test_collect_issues_scans_private_githook_runtime_entrypoint(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_RUNTIME_ENTRYPOINT_PATH,
        'from _pre_commit.entrypoint import run_pre_commit_hook as _pre_commit_entrypoint_hook\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        (
            f'{PRE_COMMIT_RUNTIME_ENTRYPOINT_TEXT}:1: avoid aliasing public import '
            '_pre_commit.entrypoint.run_pre_commit_hook as _pre_commit_entrypoint_hook; import it '
            'by its real name or use a descriptive non-private alias'
        )
    ]


def test_collect_issues_flags_githook_main_import_alias_shell(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_commit.entrypoint import run_pre_commit_hook as main',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(main())',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        (
            f'{PRE_COMMIT_ENTRYPOINT_TEXT}:2: do not alias imported callables to main in '
            'executable surfaces; import the canonical callable directly'
        )
    ]
