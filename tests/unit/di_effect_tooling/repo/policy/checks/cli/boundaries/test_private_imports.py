"""Tests for di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.imports as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _prepare_cli_args(_ctx: object, **kwargs: object) -> object:
    return TestNamespace(
        changed_only=kwargs['changed_only'],
        base=kwargs['base'],
        head=kwargs['head'],
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_violations_flags_cross_package_private_import(tmp_path: Path) -> None:
    core_root = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    stdlib_root = tmp_path / 'packages' / 'di-effect-stdlib' / 'src' / 'di_effect_stdlib'
    file_path = core_root / 'service.py'
    write_text_fixture(file_path, 'from di_effect_stdlib._private.module import value\n')
    module_roots = {
        'di_effect_core': core_root,
        'di_effect_stdlib': stdlib_root,
    }
    violations = module._collect_violations(module_roots, [file_path])  # noqa: SLF001
    assert len(violations) == 1
    assert 'private import from di_effect_stdlib' in violations[0][1][0]


def test_collect_violations_skips_same_package_private_import(tmp_path: Path) -> None:
    core_root = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    file_path = core_root / 'service.py'
    write_text_fixture(file_path, 'from di_effect_core._internal.module import value\n')
    module_roots = {'di_effect_core': core_root}
    violations = module._collect_violations(module_roots, [file_path])  # noqa: SLF001
    assert violations == []


def test_collect_violations_reports_parse_error(tmp_path: Path) -> None:
    core_root = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    stdlib_root = tmp_path / 'packages' / 'di-effect-stdlib' / 'src' / 'di_effect_stdlib'
    file_path = core_root / 'broken.py'
    write_text_fixture(file_path, 'from di_effect_stdlib._private import (\n')
    module_roots = {
        'di_effect_core': core_root,
        'di_effect_stdlib': stdlib_root,
    }
    violations = module._collect_violations(module_roots, [file_path])  # noqa: SLF001
    assert len(violations) == 1
    assert violations[0][1][0].startswith('Parse error:')


def test_resolve_package_roots_uses_canonical_module_name_for_directory_alias(
    tmp_path: Path,
) -> None:
    package_dir = tmp_path / 'packages' / 'compat-local'
    module_root = package_dir / 'src' / 'di_effect_compat'
    module_root.mkdir(parents=True, exist_ok=True)
    write_text_fixture(
        package_dir / 'pyproject.toml',
        '[project]\nname = "di-effect-compat"\nversion = "0.1.0"\n',
    )

    roots = module._resolve_package_roots(tmp_path)  # noqa: SLF001

    assert roots == {'di_effect_compat': module_root}


def test_run_skips_when_no_changed_python_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_package_roots', lambda root: {})
    monkeypatch.setattr(module, '_resolve_target_files', lambda root, base, head: [])
    exit_code = module.run(  # type: ignore[misc]
        None,
        changed_only=True,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Private import boundary skipped: no changed Python files under packages/.']


def test_run_emits_failure_report_for_private_import_violations(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    file_path = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / 'service.py'
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text('', encoding='utf-8')

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_package_roots', lambda root: {})
    monkeypatch.setattr(
        module,
        '_collect_violations',
        lambda _roots, _targets: [
            (
                file_path,
                ['line 1: private import from di_effect_stdlib: di_effect_stdlib._private.module'],
            )
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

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
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Private import boundary',
        issues=[
            'packages/di-effect-core/src/di_effect_core/service.py: line 1: private import from di_effect_stdlib: di_effect_stdlib._private.module'
        ],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Private import boundary'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_no_private_import_violations_exist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_package_roots', lambda root: {})
    monkeypatch.setattr(module, '_collect_violations', lambda _roots, _targets: [])  # noqa: SLF001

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
    assert messages == ['Private import boundary passed.']


def test_run_returns_metadata_error_exit_code_when_package_catalog_load_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_package_roots', lambda root: None)  # noqa: ARG005,SLF001

    exit_code = module.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == module.PACKAGE_METADATA_ERROR_EXIT_CODE
