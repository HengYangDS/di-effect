"""Tests for scripts.checks.check_pyproject_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_pyproject_layout as module

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_for_layout_mismatches(monkeypatch, tmp_path: Path):
    reports = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    pyproject.write_text('', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_targets', lambda _root, _selections: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(module, 'load_ecosystem_order', lambda _root: ['di-effect-core'])  # noqa: SLF001
    monkeypatch.setattr(module, 'render_pyproject', lambda _path, _order: 'expected\n')  # noqa: SLF001
    monkeypatch.setattr(
        module, 'read_text_optional', lambda _path, encoding='utf-8-sig': 'actual\n'
    )  # noqa: ARG005,SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(package=[]))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Pyproject.toml layout',
                rows=[('Packages', 1)],
                issues=['packages/pkg-demo/pyproject.toml'],
                hint='run the SSOT pyproject formatter to restore canonical ordering and layout',
                issue_title='Mismatched files',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_success_when_layout_matches(monkeypatch, tmp_path: Path):
    messages = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    pyproject.write_text('', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_targets', lambda _root, _selections: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(module, 'load_ecosystem_order', lambda _root: ['di-effect-core'])  # noqa: SLF001
    monkeypatch.setattr(module, 'render_pyproject', lambda _path, _order: 'expected\n')  # noqa: SLF001
    monkeypatch.setattr(
        module, 'read_text_optional', lambda _path, encoding='utf-8-sig': 'expected\n'
    )  # noqa: ARG005,SLF001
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
