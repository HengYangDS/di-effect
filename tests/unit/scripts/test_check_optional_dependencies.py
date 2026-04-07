"""Tests for scripts.checks.check_optional_dependencies."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_optional_dependencies as module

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
    (package_dir / 'src').mkdir(parents=True, exist_ok=True)
    (package_dir / 'pyproject.toml').write_text('', encoding='utf-8')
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
    monkeypatch.setattr(module, '_iter_package_dirs', lambda _root: [package_dir])  # noqa: SLF001
    monkeypatch.setattr(module, 'IGNORE_UNUSED', {})  # noqa: SLF001
    monkeypatch.setattr(module, 'load_pyproject', lambda _path: {})  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_extract_optional_dependencies',
        lambda _pyproject, _source_label: {'numpy', 'pytest'},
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
    monkeypatch.setattr(module, '_iter_package_dirs', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(verbose=False))  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Optional dependency usage passed: all optional() usages match package optional-dependencies.'
    ]


def test_run_emits_error_when_pyproject_is_invalid(monkeypatch, tmp_path: Path):
    messages = []
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    (package_dir / 'src').mkdir(parents=True, exist_ok=True)
    (package_dir / 'pyproject.toml').write_text('', encoding='utf-8')

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_package_dirs', lambda _root: [package_dir])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_pyproject',
        lambda _path: (_ for _ in ()).throw(ValueError('pyproject.toml: invalid table')),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run(SimpleNamespace(verbose=False))  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'Optional dependency usage error: packages/pkg-demo/pyproject.toml: invalid table.'
    ]
