"""Tests for scripts.checks.check_optional_extras."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_optional_extras as module
from tests._toml import write_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_for_optional_extra_drift(monkeypatch, tmp_path: Path):
    reports = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(pyproject, {})
    issues = [
        'packages/pkg-demo/pyproject.toml: optional group "all" missing extras: [\'gpu\']',
        'packages/pkg-demo/pyproject.toml: optional group "all" has unknown extras: [\'cpu\']',
    ]
    hint = (
        'keep optional-dependencies groups mutually exclusive and keep the all extra aligned '
        'with declared extras'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Projects', 1)],
        issues=issues,
        hint=hint,
        issue_title='Validation errors',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_pyprojects', lambda _root: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_project_table',
        lambda _path, required=False: {  # noqa: ARG005
            'name': 'demo',
            'optional-dependencies': {
                'gpu': ['numpy'],
                'all': ['demo[cpu]'],
            },
        },
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(root=None))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Optional extras',
                rows=[('Projects', 1)],
                issues=issues,
                hint=hint,
                issue_title='Validation errors',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Optional extras',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_optional_extras_are_governed(monkeypatch, tmp_path: Path):
    messages = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(pyproject, {})

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_pyprojects', lambda _root: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_project_table',
        lambda _path, required=False: {  # noqa: ARG005
            'name': 'demo',
            'optional-dependencies': {
                'gpu': ['numpy'],
                'cpu': ['pandas'],
                'all': ['demo[gpu]', 'demo[cpu]'],
            },
        },
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(root=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Optional extras passed: all optional-dependencies groups satisfy SSOT/MECE rules.'
    ]


def test_run_emits_error_when_pyproject_is_invalid(monkeypatch, tmp_path: Path):
    messages = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(pyproject, {})

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_pyprojects', lambda _root: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_project_table',
        lambda _path, required=False: (_ for _ in ()).throw(  # noqa: ARG005
            ValueError('pyproject.toml: missing [project] table')
        ),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run(SimpleNamespace(root=None))  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'Optional extras error: packages/pkg-demo/pyproject.toml: missing [project] table.'
    ]


def test_run_reports_invalid_optional_dependency_shape(monkeypatch, tmp_path: Path):
    reports = []
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_file(pyproject, {})
    issues = ['Invalid optional-dependencies in packages/pkg-demo/pyproject.toml']
    hint = (
        'keep optional-dependencies groups mutually exclusive and keep the all extra aligned '
        'with declared extras'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Projects', 1)],
        issues=issues,
        hint=hint,
        issue_title='Validation errors',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_pyprojects', lambda _root: [pyproject])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_project_table',
        lambda _path, required=False: {  # noqa: ARG005
            'name': 'demo',
            'optional-dependencies': 'not-a-mapping',
        },
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(root=None))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Optional extras',
                rows=[('Projects', 1)],
                issues=issues,
                hint=hint,
                issue_title='Validation errors',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Optional extras',
                'report_sections': report_sections,
            },
        )
    ]
