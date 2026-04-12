"""Tests for scripts.checks.check_package_build_targets."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.checks import check_package_build_targets as check
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _valid_targets():
    return {
        'tool': {
            'hatch': {
                'build': {
                    'targets': {
                        'wheel': {
                            'include': ['/src/di_effect_pkg_a'],
                            'sources': ['src'],
                            'force-include': {
                                '../../LICENSE': 'LICENSE',
                                '../../NOTICE': 'NOTICE',
                            },
                        },
                        'sdist': {
                            'force-include': {
                                '../../LICENSE': 'LICENSE',
                                '../../NOTICE': 'NOTICE',
                            },
                        },
                    }
                }
            }
        }
    }


# ============================================================================
# Tests
# ============================================================================


def test_validate_targets_accepts_force_include():
    errors = []
    check._validate_targets(  # noqa: SLF001
        _valid_targets(),
        project_name='di-effect-pkg-a',
        rel_path='packages/pkg-a/pyproject.toml',
        errors=errors,
    )
    assert errors == []


def test_validate_targets_flags_missing_sdist_force_include():
    data = _valid_targets()
    data['tool']['hatch']['build']['targets']['sdist'] = {}
    errors = []
    check._validate_targets(  # noqa: SLF001
        data,
        project_name='di-effect-pkg-a',
        rel_path='packages/pkg-a/pyproject.toml',
        errors=errors,
    )
    assert any('sdist.force-include' in error for error in errors)


def test_main_emits_failure_report_for_build_target_mismatches(monkeypatch, tmp_path):
    reports = []
    pyproject = tmp_path / 'packages' / 'pkg-a' / 'pyproject.toml'
    pyproject.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(pyproject, '')
    issues = ['packages/pkg-a/pyproject.toml: missing [tool.hatch.build.targets.wheel] table']
    report_sections = reporting_module._check_failure_sections(issues=issues)  # noqa: SLF001

    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [  # noqa: ARG005
            PackageRecord(
                name='di-effect-pkg-a',
                directory=pyproject.parent,
                pyproject_path=pyproject,
                project={'name': 'di-effect-pkg-a'},
                data={},
            )
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check,
        '_validate_targets',
        lambda data, *, project_name, rel_path, errors: errors.append(  # noqa: ARG005
            'packages/pkg-a/pyproject.toml: missing [tool.hatch.build.targets.wheel] table'
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Package build targets',
                issues=issues,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Package build targets',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_build_targets_match(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check, 'collect_package_records_or_emit_check_error', lambda title, *, root: []
    )  # noqa: ARG005,SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check.main()

    assert exit_code == 0
    assert messages == ['Package build targets passed.']


def test_main_returns_metadata_error_exit_code_when_package_catalog_load_fails(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: None,  # noqa: ARG005,SLF001
    )

    exit_code = check.main()

    assert exit_code == check.PACKAGE_METADATA_ERROR_EXIT_CODE
