"""Tests for di_effect_tooling.repo.python_ast.files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.python_ast.files import collect_python_ast_issues
from di_effect_tooling.repo.python_ast.files import has_python_shebang
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from tests._factories import write_text_fixture
from tests._githooks import PRE_COMMIT_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ROOT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands')

# ============================================================================
# Tests
# ============================================================================


def test_iter_repo_python_paths_deduplicates_and_includes_extensionless_roots(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / COMMAND_ROOT / 'sample.py', 'VALUE = 1\n')
    write_text_fixture(tmp_path / PRE_COMMIT_ENTRYPOINT_PATH, '#!/usr/bin/env python\nprint(1)\n')
    write_text_fixture(tmp_path / '.githooks' / 'shell-hook', '#!/bin/sh\necho nope\n')

    paths = [
        path.relative_to(tmp_path).as_posix()
        for path in iter_repo_python_paths(
            tmp_path,
            (COMMAND_ROOT, COMMAND_ROOT, Path('.githooks')),
            include_extensionless_roots=(Path('.githooks'),),
        )
    ]

    assert paths == [f'{COMMAND_ROOT.as_posix()}/sample.py', PRE_COMMIT_ENTRYPOINT_TEXT]


def test_iter_repo_python_paths_supports_repo_root_scan_plus_extensionless_roots(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / COMMAND_ROOT / 'sample.py', 'VALUE = 1\n')
    write_text_fixture(tmp_path / PRE_COMMIT_ENTRYPOINT_PATH, '#!/usr/bin/env python\nprint(1)\n')

    paths = [
        path.relative_to(tmp_path).as_posix()
        for path in iter_repo_python_paths(
            tmp_path,
            (Path(),),
            include_extensionless_roots=(Path('.githooks'),),
        )
    ]

    assert paths == [f'{COMMAND_ROOT.as_posix()}/sample.py', PRE_COMMIT_ENTRYPOINT_TEXT]


def test_collect_python_ast_issues_reports_parse_errors_and_uses_collector(tmp_path: Path) -> None:
    write_text_fixture(tmp_path / COMMAND_ROOT / 'good.py', 'VALUE = 1\n')
    write_text_fixture(tmp_path / COMMAND_ROOT / 'bad.py', 'def broken(:\n')

    issues = collect_python_ast_issues(
        tmp_path,
        target_paths=(tmp_path / COMMAND_ROOT / 'good.py', tmp_path / COMMAND_ROOT / 'bad.py'),
        collector=lambda module: [
            '{}: parsed {} top-level nodes'.format(
                module.rel_path_text,
                len(getattr(module.tree, 'body', [])),
            )
        ],
    )

    assert f'{COMMAND_ROOT.as_posix()}/good.py: parsed 1 top-level nodes' in issues
    assert len(issues) == 2
    assert any(
        issue.startswith(f'{COMMAND_ROOT.as_posix()}/bad.py: parse error:') for issue in issues
    )


def test_has_python_shebang_accepts_python3_and_rejects_non_python(tmp_path: Path) -> None:
    python_path = tmp_path / '.githooks' / 'pre-commit'
    shell_path = tmp_path / '.githooks' / 'pre-push'
    write_text_fixture(python_path, '#!/usr/bin/env python3\nprint(1)\n')
    write_text_fixture(shell_path, '#!/bin/sh\necho nope\n')

    assert has_python_shebang(python_path) is True
    assert has_python_shebang(shell_path) is False
