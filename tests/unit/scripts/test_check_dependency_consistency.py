"""Tests for scripts.checks.check_dependency_consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_dependency_consistency as module
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_for_dependency_drift(monkeypatch, tmp_path: Path):
    reports = []
    seen = {
        ('requests', None): {
            '==1.0': [('pkg-b', 'requests==1.0')],
            '>=2.0': [('pkg-a', 'requests>=2.0')],
        }
    }
    marker_usage = {
        'urllib3': {
            'pkg-a': {None},
            'pkg-b': {"python_version < '3.11'"},
        }
    }
    group_marker_usage = {
        'charset-normalizer': {
            'pkg-a': {
                'dependencies': {None},
                'extra:test': {"python_version < '3.11'"},
            }
        }
    }
    invalid_requirements = ['pkg-a: requests[']
    missing_min_versions = ['pkg-b: pytest']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_dependency_state',
        lambda _root: (
            2,
            seen,
            marker_usage,
            group_marker_usage,
            invalid_requirements,
            missing_min_versions,
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                package_count=2,
                conflicts=seen,
                marker_mismatches=module._find_marker_mismatches(marker_usage),  # noqa: SLF001
                group_marker_mismatches=module._find_group_marker_mismatches(  # noqa: SLF001
                    group_marker_usage
                ),
                invalid_requirements=invalid_requirements,
                missing_min_versions=missing_min_versions,
            ),
            {
                'level': 'error',
                'report_type': 'dependency_consistency',
                'report_title': 'Dependency consistency',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    package_count=2,
                    conflicts=seen,
                    marker_mismatches=module._find_marker_mismatches(marker_usage),  # noqa: SLF001
                    group_marker_mismatches=module._find_group_marker_mismatches(  # noqa: SLF001
                        group_marker_usage
                    ),
                    invalid_requirements=invalid_requirements,
                    missing_min_versions=missing_min_versions,
                ),
            },
        )
    ]


def test_main_emits_success_when_dependencies_are_consistent(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_dependency_state',
        lambda _root: (0, {}, {}, {}, [], []),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Dependency consistency passed.']


def test_main_emits_error_when_pyproject_is_invalid(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_dependency_state',
        lambda _root: (_ for _ in ()).throw(
            ValueError('packages/pkg-demo/pyproject.toml: invalid dependency table')
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module.main()

    assert exit_code == 2
    assert messages == [
        'Dependency consistency error: packages/pkg-demo/pyproject.toml: invalid dependency table.'
    ]


def test_collect_dependency_state_formats_invalid_pyproject_path(tmp_path: Path) -> None:
    pyproject = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(pyproject, '[project\nname = "pkg-demo"\n')

    with pytest.raises(ValueError, match=r'packages/pkg-demo/pyproject\.toml:'):
        module._collect_dependency_state(tmp_path)  # noqa: SLF001
