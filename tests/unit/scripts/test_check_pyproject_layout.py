"""Tests for scripts.checks.check_pyproject_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.checks import check_pyproject_layout as module
from tests._toml import write_toml_text_file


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


def test_iter_targets_accepts_canonical_name_for_directory_alias(tmp_path: Path):
    _write_package(tmp_path, 'compat-local', 'di-effect-compat')

    targets = list(module._iter_targets(tmp_path, ['di-effect-compat']))  # noqa: SLF001

    assert targets == [tmp_path / 'packages' / 'compat-local' / 'pyproject.toml']


def test_run_emits_failure_report_for_layout_mismatches(monkeypatch, tmp_path: Path):
    reports = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(pyproject, '')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_targets', lambda _root, _selections: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(module, 'load_ecosystem_order', lambda _root: ['di-effect-core'])  # noqa: SLF001
    monkeypatch.setattr(module, 'render_pyproject', lambda _path, _order: 'expected\n')  # noqa: SLF001
<<<<<<< HEAD
    monkeypatch.setattr(
        module, 'read_text_optional', lambda _path, encoding='utf-8': 'actual\n'
    )  # noqa: ARG005,SLF001
||||||| a4a8a6a8c
    monkeypatch.setattr(
        module, 'read_text_optional', lambda _path, encoding='utf-8-sig': 'actual\n'
    )  # noqa: ARG005,SLF001
=======
    monkeypatch.setattr(module, 'read_text_optional', lambda _path, encoding='utf-8': 'actual\n')  # noqa: ARG005,SLF001
>>>>>>> dev
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(package=[]))  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Pyproject.toml layout',
        rows=[('Packages', 1)],
        issues=['packages/pkg-demo/pyproject.toml'],
        hint='run the SSOT pyproject formatter to restore canonical ordering and layout',
        issue_title='Mismatched files',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Pyproject.toml layout'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_layout_matches(monkeypatch, tmp_path: Path):
    messages = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(pyproject, '')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_targets', lambda _root, _selections: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(module, 'load_ecosystem_order', lambda _root: ['di-effect-core'])  # noqa: SLF001
    monkeypatch.setattr(module, 'render_pyproject', lambda _path, _order: 'expected\n')  # noqa: SLF001
<<<<<<< HEAD
    monkeypatch.setattr(
        module, 'read_text_optional', lambda _path, encoding='utf-8': 'expected\n'
    )  # noqa: ARG005,SLF001
||||||| a4a8a6a8c
    monkeypatch.setattr(
        module, 'read_text_optional', lambda _path, encoding='utf-8-sig': 'expected\n'
    )  # noqa: ARG005,SLF001
=======
    monkeypatch.setattr(module, 'read_text_optional', lambda _path, encoding='utf-8': 'expected\n')  # noqa: ARG005,SLF001
>>>>>>> dev
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(package=[]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Pyproject.toml layout passed: all package pyproject files match the SSOT formatter.'
    ]


def test_run_emits_error_when_package_selection_is_invalid(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_targets',
        lambda _root, _selections: (_ for _ in ()).throw(ValueError('Unknown package(s): missing')),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run(SimpleNamespace(package=['missing']))  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Pyproject.toml layout error: Unknown package(s): missing.']
