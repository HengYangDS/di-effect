"""Tests for the package-owned githook layout CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.filesystem.githooks as module
import di_effect_tooling.repo.policy.checks.surfaces.layout.githooks as surface_module
from tests._factories import write_text_fixture
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_allows_extensionless_entrypoints_and_private_modules(
    tmp_path: Path,
) -> None:
    write_text_fixture(tmp_path / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')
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
    private_module = write_text_fixture(tmp_path / '.githooks' / '_hook' / 'repo' / 'env.py')
    entrypoint = write_text_fixture(
        tmp_path / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n'
    )
    monkeypatch.setattr(
        surface_module,
        'git_changed_files',
        lambda _root, _base, _head: [
            '.githooks/support.py',
            '.githooks/_hook/repo/env.py',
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

    exit_code = module.run(  # type: ignore[misc]
        None,
        changed_only=True,
        base='origin/main',
        head='HEAD',
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Githook layout skipped: no changed .githooks Python layout targets.']


def test_run_emits_failure_report_for_noncanonical_top_level_githook_python_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    offender = write_text_fixture(tmp_path / '.githooks' / 'support.py')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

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
    write_text_fixture(tmp_path / '.githooks' / 'pre-commit', '#!/usr/bin/env python\n')
    write_text_fixture(tmp_path / '.githooks' / '_pre_commit' / 'entrypoint.py')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Githook layout passed.']
