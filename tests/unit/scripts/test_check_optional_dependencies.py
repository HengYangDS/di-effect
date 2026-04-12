"""Tests for scripts.checks.check_optional_dependencies."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.checks import check_optional_dependencies as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_render_mismatch_issue_supports_verbose_blocks():
    issue = module._render_mismatch_issue(  # noqa: SLF001
        'pkg-demo',
        {'pandas'},
        {'pytest'},
        verbose=True,
    )

    assert issue == (
        'pkg-demo\nmissing in optional-dependencies: pandas\nunused optional-dependencies: pytest'
    )


def test_run_emits_failure_report_for_optional_dependency_drift(monkeypatch, tmp_path: Path):
    reports = []
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    pyproject = package_dir / 'pyproject.toml'
    (package_dir / 'src').mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(pyproject, '')
    issues = [
        'pkg-demo: missing in optional-dependencies: pandas; unused optional-dependencies: pytest'
    ]
    hint = (
        'align optional() usage with project.optional-dependencies and remove stale '
        'dependency declarations or update the ignore policy'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        rows=[('Packages', 1)],
        issues=issues,
        hint=hint,
        issue_title='Package mismatches',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'IGNORE_UNUSED', {})  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [  # noqa: ARG005
            PackageRecord(
                name='pkg-demo',
                directory=package_dir,
                pyproject_path=pyproject,
                project={'name': 'pkg-demo'},
                data={},
            )
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_extract_optional_dependencies',
        lambda _package: {'numpy', 'pytest'},
    )  # noqa: SLF001
    monkeypatch.setattr(module, '_scan_optional_usage', lambda _src_dir: {'numpy', 'pandas'})  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(verbose=False))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Optional dependency usage',
                rows=[('Packages', 1)],
                issues=issues,
                hint=hint,
                issue_title='Package mismatches',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Optional dependency usage',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_optional_dependency_usage_matches(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(verbose=False))  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Optional dependency usage passed: all optional() usages match package optional-dependencies.'
    ]


def test_run_emits_error_when_pyproject_is_invalid(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: (  # noqa: ARG005
            messages.append(
                'Optional dependency usage error: packages/pkg-demo/pyproject.toml: invalid table.'
            ),
            None,
        )[1],
    )  # noqa: SLF001

    exit_code = module._run(SimpleNamespace(verbose=False))  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'Optional dependency usage error: packages/pkg-demo/pyproject.toml: invalid table.'
    ]
