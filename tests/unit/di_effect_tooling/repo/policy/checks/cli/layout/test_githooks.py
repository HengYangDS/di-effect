"""Tests for the package-owned githook layout CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.filesystem.githooks as module
import di_effect_tooling.repo.policy.checks.surfaces.layout.githooks as surface_module
from tests._factories import write_text_fixture
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Tests
# ============================================================================


def _hook_entrypoint_text() -> str:
    return '\n'.join(
        (
            '#!/usr/bin/env python',
            'import _hook.repo.interpreter as hook_interpreter',
            'def main() -> int:',
            '    hook_interpreter.ensure_hook_runtime(__file__)',
            '    import _hook.repo.loading as repo_loading',
            '    repo_loading.ensure_repo_import_paths()',
            '    return 0',
            "if __name__ == '__main__':",
            '    raise SystemExit(main())',
            '',
        )
    )


def test_collect_issues_allows_extensionless_entrypoints_and_private_modules(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / '.githooks' / 'pre-commit', _hook_entrypoint_text())
    write_text_fixture(tmp_path / '.githooks' / '_pre_commit' / 'entrypoint.py')
    write_text_fixture(tmp_path / '.githooks' / '_hook' / 'repo' / 'env.py')

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == []


def test_collect_issues_flags_noncanonical_top_level_private_helper(tmp_path: Path) -> None:
    write_text_fixture(tmp_path / '.githooks' / '_flat_helper.py')

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        (
            '.githooks/_flat_helper.py: top-level `.githooks/_*.py` helper modules are retired; '
            'use `.githooks/_hook/` or a hook-family private package instead'
        )
    ]


def test_collect_issues_flags_noncanonical_top_level_python_module(tmp_path: Path) -> None:
    write_text_fixture(tmp_path / '.githooks' / 'support.py')

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        (
            '.githooks/support.py: top-level `.githooks/*.py` modules are retired; keep git '
            'entrypoints extensionless'
        )
    ]


def test_collect_issues_flags_retired_top_level_hook_python_module(tmp_path: Path) -> None:
    write_text_fixture(tmp_path / '.githooks' / 'pre_push_runtime.py')

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        (
            '.githooks/pre_push_runtime.py: top-level `.githooks/*.py` modules are retired; keep '
            'git entrypoints extensionless'
        )
    ]


def test_collect_issues_flags_extensionless_entrypoint_without_runtime_guard(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        (
            '.githooks/pre-commit: top-level Git hook entrypoints must call the shared Python '
            '3.12 runtime-floor guard before importing repo hook modules'
        )
    ]


def test_collect_issues_flags_extensionless_entrypoint_with_late_runtime_guard(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / '.githooks' / 'pre-commit',
        '\n'.join(
            (
                '#!/usr/bin/env python',
                'import _hook.repo.interpreter as hook_interpreter',
                'import _hook.repo.loading as repo_loading',
                'hook_interpreter.ensure_hook_runtime(__file__)',
                '',
            )
        ),
    )

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        '.githooks/pre-commit: runtime-floor guard must run before importing `_hook.repo.loading`'
    ]


def test_collect_issues_flags_private_githook_module_with_python_shebang(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / '.githooks' / '_pre_commit' / 'entrypoint.py', '#!/usr/bin/env python\n'
    )

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        (
            '.githooks/_pre_commit/entrypoint.py: private `.githooks/**/*.py` modules are '
            'import-only; remove the Python shebang and keep executable hook entrypoints at '
            'top-level extensionless paths'
        )
    ]


def test_collect_issues_flags_private_githook_module_with_python3_shebang(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / '.githooks' / '_pre_commit' / 'entrypoint.py', '#!/usr/bin/env python3\n'
    )

    issues = module.collect_githook_layout_issues(tmp_path)

    assert issues == [
        (
            '.githooks/_pre_commit/entrypoint.py: private `.githooks/**/*.py` modules are '
            'import-only; remove the Python shebang and keep executable hook entrypoints at '
            'top-level extensionless paths'
        )
    ]


def test_resolve_target_files_includes_changed_governed_githook_surfaces(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    offender = write_text_fixture(tmp_path / '.githooks' / 'support.py')
    private_module = write_text_fixture(tmp_path / '.githooks' / '_hook' / 'repo' / 'loading.py')
    entrypoint = write_text_fixture(
        tmp_path / '.githooks' / 'pre-commit',
        _hook_entrypoint_text(),
    )
    monkeypatch.setattr(
        surface_module,
        'git_changed_files',
        lambda _root, _base, _head: [
            '.githooks/support.py',
            '.githooks/_hook/repo/loading.py',
            '.githooks/pre-commit',
        ],
    )

    targets = module.resolve_changed_githook_layout_targets(
        tmp_path,
        base='origin/main',
        head='HEAD',
    )

    assert targets == [offender.resolve(), private_module.resolve(), entrypoint.resolve()]


def test_run_skips_when_no_changed_githook_python_layout_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_changed_githook_layout_targets',
        lambda root, base, head: [],  # noqa: ARG005
    )

    exit_code = module.main(['--changed-only', '--base', 'origin/main', '--head', 'HEAD'])

    assert exit_code == 0
    assert messages == ['Githook layout skipped: no changed .githooks Python layout targets.']


def test_run_emits_failure_report_for_noncanonical_top_level_githook_python_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    offender = write_text_fixture(tmp_path / '.githooks' / 'support.py')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        [
            (
                f'{offender.relative_to(tmp_path).as_posix()}: top-level `.githooks/*.py` modules are retired; keep git entrypoints '
                'extensionless'
            )
        ],
    )


def test_run_emits_success_when_no_top_level_githook_python_files_exist(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    write_text_fixture(tmp_path / '.githooks' / 'pre-commit', _hook_entrypoint_text())
    write_text_fixture(tmp_path / '.githooks' / '_pre_commit' / 'entrypoint.py')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main([])

    assert exit_code == 0
    assert messages == ['Githook layout passed.']
