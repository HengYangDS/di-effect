"""Tests for scripts.checks.check_assembly_dependency_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.checks import check_assembly_dependency_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _package_record(tmp_path: Path, package_name: str, **project_fields) -> PackageRecord:
    project = {'name': package_name, **project_fields}
    package_dir = tmp_path / 'packages' / package_name
    return PackageRecord(
        name=package_name,
        directory=package_dir,
        pyproject_path=package_dir / 'pyproject.toml',
        project=project,
        data={'project': project},
    )

<<<<<<< HEAD
||||||| a4a8a6a8c
=======

>>>>>>> dev
# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_contracts_match(monkeypatch, tmp_path: Path) -> None:
    messages = []
    package_records = [
        _package_record(tmp_path, 'di-effect-core'),
        _package_record(tmp_path, 'di-effect-cli'),
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: package_records,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_allowed_dependency_map',
        lambda: {'di-effect-core': set(), 'di-effect-cli': {'di-effect-core'}},
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda package, source_label='project': (  # noqa: ARG005
            set() if package.name == 'di-effect-core' else {'di-effect-core'}
        ),
    )
    monkeypatch.setattr(
        module,
        '_raw_compat_provider_dependencies',
        lambda package, source_label='project': [],  # noqa: ARG005
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Assembly dependency contracts passed: validated 2 package contract(s).']


def test_run_emits_failure_report_when_contract_issues_exist(monkeypatch, tmp_path: Path) -> None:
    reports = []
    package_records = [
        _package_record(tmp_path, 'di-effect-core'),
        _package_record(tmp_path, 'di-effect-cli'),
        _package_record(tmp_path, 'di-effect-api'),
    ]

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: package_records,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_allowed_dependency_map',
        lambda: {
            'di-effect-core': set(),
            'di-effect-api': {'di-effect-core'},
            'di-effect-extra': set(),
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda package, source_label='project': (  # noqa: ARG005
            {'di-effect-data'}
            if package.name == 'di-effect-api'
            else {'di-effect-core'}
            if package.name == 'di-effect-cli'
            else set()
        ),
    )
    monkeypatch.setattr(
        module,
        'COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP',
        {'attrs': ('di-effect-compat', 'compat.attrs')},
    )
    monkeypatch.setattr(
        module,
        '_raw_compat_provider_dependencies',
        lambda package, source_label='project': (  # noqa: ARG005
            ['attrs'] if package.name == 'di-effect-core' else []
        ),
    )
    monkeypatch.setattr(module, 'emit_report', _capture)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                package_count=3,
                policy_violations=[
                    module._render_raw_compat_provider_violation(  # noqa: SLF001
                        'di-effect-core',
                        ['attrs'],
                    )
                ],
                missing_contracts=['di-effect-cli'],
                stale_contracts=['di-effect-extra'],
                dependency_violations=[
                    "di-effect-api: unexpected internal deps ['di-effect-data'] (allowed ['di-effect-core'])"
                ],
            ),
            {
                'level': 'error',
                'report_type': 'assembly_dependency_contracts',
                'report_title': 'Assembly Dependency Contracts',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    package_count=3,
                    policy_violations=[
                        module._render_raw_compat_provider_violation(  # noqa: SLF001
                            'di-effect-core',
                            ['attrs'],
                        )
                    ],
                    missing_contracts=['di-effect-cli'],
                    stale_contracts=['di-effect-extra'],
                    dependency_violations=[
                        "di-effect-api: unexpected internal deps ['di-effect-data'] (allowed ['di-effect-core'])"
                    ],
                ),
            },
        )
    ]


def test_run_emits_failure_for_keep_package_dependency_on_folded_residue(
    monkeypatch, tmp_path: Path
) -> None:
    reports = []
    package_records = [_package_record(tmp_path, 'di-effect-cli')]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: package_records,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_allowed_dependency_map',
        lambda: {'di-effect-cli': {'di-effect-collections', 'di-effect-core'}},
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda package, source_label='project': {'di-effect-collections'},  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_raw_compat_provider_dependencies',
        lambda package, source_label='project': [],  # noqa: ARG005
    )
<<<<<<< HEAD
    monkeypatch.setattr(module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs)))

    exit_code = module._run()  # noqa: SLF001

    residue_violation = (
        "di-effect-cli: active package must not depend on folded residue "
||||||| a4a8a6a8c
=======
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module._run()  # noqa: SLF001

    residue_violation = (
        'di-effect-cli: active package must not depend on folded residue '
>>>>>>> dev
        "'di-effect-collections'; route through canonical host 'di-effect-stdlib'"
    )
    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                package_count=1,
                policy_violations=[residue_violation],
                missing_contracts=[],
                stale_contracts=[],
                dependency_violations=[],
            ),
            {
                'level': 'error',
                'report_type': 'assembly_dependency_contracts',
                'report_title': 'Assembly Dependency Contracts',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    package_count=1,
                    policy_violations=[residue_violation],
                    missing_contracts=[],
                    stale_contracts=[],
                    dependency_violations=[],
                ),
            },
        )
    ]


def test_run_emits_error_when_loading_pyproject_fails(monkeypatch, tmp_path: Path) -> None:
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: (  # noqa: ARG005
            messages.append('Assembly dependency contracts error: invalid pyproject payload.'),
            None,
        )[1],
    )

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Assembly dependency contracts error: invalid pyproject payload.']


def test_run_emits_error_when_dependency_shape_is_invalid(monkeypatch, tmp_path: Path) -> None:
    messages = []
    package_record = _package_record(
        tmp_path,
        'di-effect-core',
        dependencies='attrs>=22',
    )

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [package_record],  # noqa: ARG005
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'Assembly dependency contracts error: Invalid dependencies in '
        'packages/di-effect-core/pyproject.toml.'
    ]
