"""Tests for scripts.checks.check_typevar_imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_typevar_imports as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_extract_typevar_names_reads_assignments_and_annotations(tmp_path: Path):
    types_path = _write(
        tmp_path / 'types.py',
        '\n'.join(
            [
                'from typing import TypeVar',
                "T = TypeVar('T')",
                "U: object = TypeVar('U')",
            ]
        )
        + '\n',
    )

    names = module._extract_typevar_names(types_path)  # noqa: SLF001

    assert names == {'T', 'U'}


def test_find_local_typevars_flags_canonical_redefinitions(tmp_path: Path):
    types_path = _write(
        tmp_path / 'types.py',
        "from typing import TypeVar\nT = TypeVar('T')\n",
    )
    file_path = _write(
        tmp_path / 'service.py',
        '\n'.join(
            [
                'from typing import TypeVar',
                "T = TypeVar('T')",
                "Local = TypeVar('Local')",
            ]
        )
        + '\n',
    )

    violations = list(
        module._find_local_typevars(  # noqa: SLF001
            file_path=file_path,
            canonical={'T'},
            types_path=types_path,
        )
    )

    assert len(violations) == 1
    assert violations[0].name == 'T'
    assert violations[0].line == 2


def test_check_files_requires_types_module(tmp_path: Path):
    _write(
        tmp_path / 'service.py',
        "from typing import TypeVar\nT = TypeVar('T')\n",
    )

    try:
        module._check_files([str(tmp_path)])  # noqa: SLF001
    except FileNotFoundError as exc:
        assert 'types.py not found' in str(exc)
    else:
        raise AssertionError('Expected FileNotFoundError when types.py is missing')


def test_run_emits_failure_report_when_violations_exist(monkeypatch, tmp_path: Path):
    reports = []
    service_path = tmp_path / 'pkg' / 'service.py'
    violation = module._Violation(  # noqa: SLF001
        file=service_path,
        line=7,
        name='T',
        message="Canonical TypeVar 'T' should be imported from types.py",
    )
    issues = [
        "{0}:7: Canonical TypeVar 'T' should be imported from types.py".format(
            module._display_path(service_path)  # noqa: SLF001
        )
    ]
    hint = 'define canonical TypeVars in types.py and import them instead of redefining them'
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Files', 1)],
        issues=issues,
        hint=hint,
    )

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(module, '_check_files', lambda paths: [violation])
    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = module._run([str(tmp_path)])  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'TypeVar imports',
                rows=[('Files', 1)],
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'TypeVar imports',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_no_violations_exist(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(module, '_check_files', lambda paths: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run([str(tmp_path)])  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['TypeVar imports passed.']
