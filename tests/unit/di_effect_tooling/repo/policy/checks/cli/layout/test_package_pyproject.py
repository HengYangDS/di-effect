"""Tests for the package-owned package-pyproject layout check CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.pyproject.package_pyproject as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_package(tmp_path: Path, directory_name: str, package_name: str) -> Path:
    """Write one minimal package pyproject for layout selection tests."""
    package_dir = tmp_path / 'packages' / directory_name
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        package_dir / 'pyproject.toml',
        {'project': {'name': package_name, 'version': '0.1.0'}},
    )
    return package_dir / 'pyproject.toml'


# ============================================================================
# Tests
# ============================================================================


def test_iter_targets_accepts_canonical_name_for_directory_alias(tmp_path: Path) -> None:
    _write_package(tmp_path, 'alias-local', 'di-effect-example')

    targets = list(module._iter_targets(tmp_path, ['di-effect-example']))  # noqa: SLF001

    assert targets == [tmp_path / 'packages' / 'alias-local' / 'pyproject.toml']


def test_run_emits_failure_report_for_layout_mismatches(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(pyproject, '')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_targets', lambda _root, _selections: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(module, 'load_ecosystem_order', lambda _root: ['di-effect-core'])  # noqa: SLF001
    monkeypatch.setattr(module, 'render_pyproject', lambda _path, _order: 'expected\n')  # noqa: SLF001
    monkeypatch.setattr(module, 'read_text_optional', lambda _path, encoding='utf-8': 'actual\n')  # noqa: ARG005,SLF001

    exit_code = module._run_package_pyproject_layout_check(  # noqa: SLF001
        TestNamespace(package=[])
    )

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        ['packages/pkg-demo/pyproject.toml'],
        rows=[('Packages', 1)],
        issue_title='Mismatched files',
        require_sections=True,
    )


def test_run_emits_success_when_layout_matches(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(pyproject, '')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_targets', lambda _root, _selections: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(module, 'load_ecosystem_order', lambda _root: ['di-effect-core'])  # noqa: SLF001
    monkeypatch.setattr(module, 'render_pyproject', lambda _path, _order: 'expected\n')  # noqa: SLF001
    monkeypatch.setattr(module, 'read_text_optional', lambda _path, encoding='utf-8': 'expected\n')  # noqa: ARG005,SLF001

    exit_code = module._run_package_pyproject_layout_check(  # noqa: SLF001
        TestNamespace(package=[])
    )

    assert exit_code == 0
    assert messages == [
        'Pyproject.toml layout passed: all package pyproject files match the SSOT formatter.'
    ]


def test_run_emits_error_when_package_selection_is_invalid(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_targets',
        lambda _root, _selections: (_ for _ in ()).throw(ValueError('Unknown package(s): missing')),
    )  # noqa: SLF001

    exit_code = module._run_package_pyproject_layout_check(  # noqa: SLF001
        TestNamespace(package=['missing'])
    )

    assert exit_code == 2
    assert messages == ['Pyproject.toml layout error: Unknown package(s): missing.']


def test_run_projects_cyclopts_payload_to_package_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def _fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, '_run_package_pyproject_layout_check', _fake_run)

    exit_code = module.run(package=['di-effect-core', 'di-effect-tooling'])

    assert exit_code == 0
    assert len(captured) == 1
    assert captured[0].package == ['di-effect-core', 'di-effect-tooling']
