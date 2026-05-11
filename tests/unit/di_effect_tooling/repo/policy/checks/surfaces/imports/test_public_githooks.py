"""Tests for `.githooks` support in public import contract scan helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.imports.public as module
from di_effect_stdlib.io.text import write_text
from tests._githooks import PRE_COMMIT_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT
from tests._githooks import PREPARE_COMMIT_MSG_ENTRYPOINT_PATH
from tests._githooks import PREPARE_COMMIT_MSG_ENTRYPOINT_TEXT

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    write_text(path, content, encoding='utf-8', ensure_parent=True)
    return path


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_scans_extensionless_githook_entrypoint_when_explicitly_targeted(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path / PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\nfrom di_effect_core import Injector\n',
    )

    issues = module.collect_public_import_contract_issues(
        tmp_path,
        [PRE_COMMIT_ENTRYPOINT_TEXT],
    )

    assert issues == [
        (
            f'{PRE_COMMIT_ENTRYPOINT_TEXT}:2: public symbol `Injector` must use '
            '`from di_effect_core.injector.variants.core import Injector` instead of '
            '`from di_effect_core import Injector`'
        )
    ]


def test_collect_issues_scans_extensionless_githook_entrypoints_from_directory_targets(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path / PREPARE_COMMIT_MSG_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\nfrom di_effect_core.result import Result\n',
    )

    issues = module.collect_public_import_contract_issues(
        tmp_path,
        [PRE_COMMIT_ENTRYPOINT_PATH.parent.as_posix()],
    )

    assert issues == [
        (
            f'{PREPARE_COMMIT_MSG_ENTRYPOINT_TEXT}:2: public symbol `Result` must use '
            '`from di_effect_core.result.base import Result` instead of '
            '`from di_effect_core.result import Result`'
        )
    ]
