"""Tests for scripts.checks.check_assembly_dependency_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_assembly_dependency_contracts as module

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_contracts_match(monkeypatch, tmp_path: Path) -> None:
    messages = []
    pyprojects = [
        tmp_path / 'packages' / 'di-effect-core' / 'pyproject.toml',
        tmp_path / 'packages' / 'di-effect-cli' / 'pyproject.toml',
    ]
    package_names = {
        pyprojects[0]: 'di-effect-core',
        pyprojects[1]: 'di-effect-cli',
    }

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_pyproject_paths', lambda root: pyprojects)
    monkeypatch.setattr(
        module,
        'load_pyproject',
        lambda path: {'project': {'name': package_names[path]}},
    )
    monkeypatch.setattr(
        module,
        '_allowed_dependency_map',
        lambda: {'di-effect-core': set(), 'di-effect-cli': {'di-effect-core'}},
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda project: set() if project['name'] == 'di-effect-core' else {'di-effect-core'},
    )
    monkeypatch.setattr(
        module, '_raw_compat_provider_dependencies', lambda package_name, project: []
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Assembly dependency contracts passed: validated 2 package contract(s).']


def test_run_emits_failure_report_when_contract_issues_exist(monkeypatch, tmp_path: Path) -> None:
    reports = []
    pyprojects = [
        tmp_path / 'packages' / 'di-effect-core' / 'pyproject.toml',
        tmp_path / 'packages' / 'di-effect-cli' / 'pyproject.toml',
        tmp_path / 'packages' / 'di-effect-api' / 'pyproject.toml',
    ]
    package_names = {
        pyprojects[0]: 'di-effect-core',
        pyprojects[1]: 'di-effect-cli',
        pyprojects[2]: 'di-effect-api',
    }

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_pyproject_paths', lambda root: pyprojects)
    monkeypatch.setattr(
        module,
        'load_pyproject',
        lambda path: {'project': {'name': package_names[path]}},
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
        lambda project: (
            {'di-effect-data'}
            if project['name'] == 'di-effect-api'
            else {'di-effect-core'}
            if project['name'] == 'di-effect-cli'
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
        lambda package_name, project: ['attrs'] if package_name == 'di-effect-core' else [],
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


def test_run_emits_error_when_loading_pyproject_fails(monkeypatch, tmp_path: Path) -> None:
    messages = []
    pyproject = tmp_path / 'packages' / 'di-effect-core' / 'pyproject.toml'

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_pyproject_paths', lambda root: [pyproject])
    monkeypatch.setattr(
        module,
        'load_pyproject',
        lambda path: (_ for _ in ()).throw(ValueError('invalid pyproject payload')),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Assembly dependency contracts error: invalid pyproject payload.']
