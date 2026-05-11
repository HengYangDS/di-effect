"""Tests for the package-owned test-layout CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.checks as module
import di_effect_tooling.repo.policy.checks.surfaces.layout.tests as surface_module
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import patch_declared_check

# ============================================================================
# Tests
# ============================================================================


def _report_module() -> object:
    return SimpleNamespace(main=module.TESTS_CHECK)


def _patch_repo_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    patch_declared_check(
        monkeypatch,
        module,
        'TESTS_CHECK',
        entrypoint_attr='tests_main',
        resolve_root=lambda: tmp_path,
    )


def test_main_skips_when_tests_directory_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.tests_main([])

    assert exit_code == 0
    assert messages == ['Test layout skipped: tests/ directory not found.']


def test_main_emits_failure_report_when_layer_root_contains_test_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    tests_root = tmp_path / 'tests'
    tests_root.mkdir()
    offender = tests_root / 'unit' / 'test_root.py'

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setattr(
        surface_module,
        '_check_layer',
        lambda layer_root, allowed_files, *, blocked_prefixes=(): (
            [offender] if layer_root.name == 'unit' else []
        ),
    )

    exit_code = module.tests_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        ['tests/unit/test_root.py'],
        require_sections=True,
    )


def test_main_emits_success_when_tests_are_nested_under_components(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    (tmp_path / 'tests').mkdir()

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setattr(
        surface_module,
        '_check_layer',
        lambda layer_root, allowed_files, *, blocked_prefixes=(): [],
    )

    exit_code = module.tests_main([])

    assert exit_code == 0
    assert messages == ['Test layout passed.']


def test_main_emits_failure_report_when_nested_root_contains_new_flat_tests(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    nested_root = (
        tmp_path
        / 'tests'
        / 'unit'
        / 'di_effect_tooling'
        / 'docs'
        / 'checks'
        / 'commands'
        / 'content'
    )
    nested_root.mkdir(parents=True)
    offender = nested_root / 'test_new_flat_surface.py'
    offender.write_text('def test_demo():\n    assert True\n', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.tests_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        ['tests/unit/di_effect_tooling/docs/checks/commands/content/test_new_flat_surface.py'],
    )


def test_main_rejects_nested_scaffold_prefix_even_when_allowlisted(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    nested_root = (
        tmp_path
        / 'tests'
        / 'unit'
        / 'di_effect_tooling'
        / 'docs'
        / 'checks'
        / 'commands'
        / 'content'
    )
    nested_root.mkdir(parents=True)
    offender = nested_root / 'test_scaffold_future_split.py'
    offender.write_text('def test_demo():\n    assert True\n', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setitem(
        surface_module.NESTED_ROOT_ALLOWED_FILES,
        Path('unit/di_effect_tooling/docs/checks/commands/content'),
        {'__init__.py', offender.name},
    )
    monkeypatch.setitem(
        surface_module.NESTED_ROOT_BLOCKED_PREFIXES,
        Path('unit/di_effect_tooling/docs/checks/commands/content'),
        ('test_scaffold_',),
    )

    exit_code = module.tests_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        ['tests/unit/di_effect_tooling/docs/checks/commands/content/test_scaffold_future_split.py'],
    )


def test_main_rejects_exact_blocked_file_under_package_test_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    tooling_root = tmp_path / 'tests' / 'unit' / 'di_effect_tooling'
    tooling_root.mkdir(parents=True)
    offender = tooling_root / 'test_repo_bootstrap.py'
    offender.write_text('def test_demo():\n    assert True\n', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)
    monkeypatch.setitem(
        surface_module.NESTED_ROOT_BLOCKED_FILES,
        Path('unit/di_effect_tooling'),
        {offender.name},
    )

    exit_code = module.tests_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        ['tests/unit/di_effect_tooling/test_repo_bootstrap.py'],
    )
