"""Tests for di_effect_tooling.repo.policy.checks.cli.dependencies.assembly_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import pytest

import di_effect_tooling.repo.policy.checks.cli.dependencies.assembly_contracts as module
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.policy.topology.loading import PackageTopologyRecord
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.support.reporting import capture_message_sink

# ============================================================================
# Private Helpers
# ============================================================================


def _package_record(tmp_path: Path, package_name: str, **project_fields: object) -> PackageRecord:
    project = {'name': package_name, **project_fields}
    package_dir = tmp_path / 'packages' / package_name
    return PackageRecord(
        name=package_name,
        directory=package_dir,
        pyproject_path=package_dir / 'pyproject.toml',
        project=project,
        data={'project': project},
    )


def _topology_record(
    name: str,
    *,
    disposition: str = 'keep',
    target: Optional[str] = None,
) -> PackageTopologyRecord:
    return PackageTopologyRecord(
        name=name,
        track='capability',
        role='subject',
        disposition=disposition,
        reason='test record',
        target=target,
    )


def _expected_failure_report(
    *,
    package_count: int,
    policy_violations: object,
    missing_contracts: object,
    stale_contracts: object,
    dependency_violations: object,
) -> object:
    sections = module._failure_report_sections(  # noqa: SLF001
        package_count=package_count,
        policy_violations=policy_violations,
        missing_contracts=missing_contracts,
        stale_contracts=stale_contracts,
        dependency_violations=dependency_violations,
    )
    return (
        render_report_payload('Assembly Dependency Contracts', sections),
        {
            'level': 'error',
            'report_type': 'assembly_dependency_contracts',
            'report_title': 'Assembly Dependency Contracts',
            'report_sections': sections,
        },
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_contracts_match(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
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
        '_raw_python_portability_provider_dependencies',
        lambda package, source_label='project': [],  # noqa: ARG005
    )
    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Assembly dependency contracts passed: validated 2 package contract(s).']


def test_run_emits_failure_report_when_contract_issues_exist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    package_records = [
        _package_record(tmp_path, 'di-effect-core'),
        _package_record(tmp_path, 'di-effect-cli'),
        _package_record(tmp_path, 'di-effect-surface'),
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
        lambda: {
            'di-effect-core': set(),
            'di-effect-surface': {'di-effect-core'},
            'di-effect-extra': set(),
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda package, source_label='project': (  # noqa: ARG005
            {'di-effect-data'}
            if package.name == 'di-effect-surface'
            else {'di-effect-core'}
            if package.name == 'di-effect-cli'
            else set()
        ),
    )
    monkeypatch.setattr(
        module,
        'PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP',
        {'attrs': ('di-effect-compat', 'python_portability.attrs')},
    )
    monkeypatch.setattr(
        module,
        '_raw_python_portability_provider_dependencies',
        lambda package, source_label='project': (  # noqa: ARG005
            ['attrs'] if package.name == 'di-effect-core' else []
        ),
    )
    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        _expected_failure_report(
            package_count=3,
            policy_violations=[
                'di-effect-extra: assembly dependency contract row references unknown or retired package',
                module._render_raw_python_portability_provider_violation(  # noqa: SLF001
                    'di-effect-core',
                    ['attrs'],
                ),
            ],
            missing_contracts=['di-effect-cli'],
            stale_contracts=['di-effect-extra'],
            dependency_violations=[
                "di-effect-surface: unexpected internal deps ['di-effect-data'] (allowed ['di-effect-core'])"
            ],
        )
    ]


def test_run_emits_failure_for_keep_package_dependency_on_folded_residue(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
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
        lambda: {'di-effect-cli': {'di-effect-core', 'di-effect-distributed'}},
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda package, source_label='project': {'di-effect-distributed'},  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_raw_python_portability_provider_dependencies',
        lambda package, source_label='project': [],  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_package_topology_by_name',
        lambda: {
            'di-effect-cli': _topology_record('di-effect-cli'),
            'di-effect-core': _topology_record(
                'di-effect-core',
                target=None,
            ),
            'di-effect-distributed': _topology_record(
                'di-effect-distributed',
                disposition='fold',
                target='di-effect-data',
            ),
        },
    )
    exit_code = module._run()  # noqa: SLF001

    residue_violation = (
        'di-effect-cli: active package must not depend on folded residue '
        "'di-effect-distributed'; route through canonical host 'di-effect-data'"
    )
    contract_violation = (
        'di-effect-cli: active package must not allow folded residue '
        "'di-effect-distributed' in assembly contracts; route through canonical host "
        "'di-effect-data'"
    )
    assert exit_code == 1
    assert reports == [
        _expected_failure_report(
            package_count=1,
            policy_violations=[contract_violation, residue_violation],
            missing_contracts=[],
            stale_contracts=[],
            dependency_violations=[],
        )
    ]


def test_run_emits_failure_when_contract_references_retired_dependency(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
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
        lambda: {'di-effect-cli': {'di-effect-core', 'di-effect-retired'}},
    )
    monkeypatch.setattr(
        module,
        '_collect_internal_dependencies',
        lambda package, source_label='project': set(),  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_raw_python_portability_provider_dependencies',
        lambda package, source_label='project': [],  # noqa: ARG005
    )
    exit_code = module._run()  # noqa: SLF001

    policy_violation = (
        'di-effect-cli: assembly dependency contract references unknown or retired package '
        "'di-effect-retired'"
    )
    assert exit_code == 1
    assert reports == [
        _expected_failure_report(
            package_count=1,
            policy_violations=[policy_violation],
            missing_contracts=[],
            stale_contracts=[],
            dependency_violations=[],
        )
    ]


def test_run_emits_error_when_loading_pyproject_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: (  # noqa: ARG005
            emit('Assembly dependency contracts error: invalid pyproject payload.'),
            None,
        )[1],
    )

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Assembly dependency contracts error: invalid pyproject payload.']


def test_run_emits_error_when_dependency_shape_is_invalid(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    package_record = _package_record(
        tmp_path,
        'di-effect-core',
        dependencies='attrs>=22',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [package_record],  # noqa: ARG005
    )

    exit_code = module._run()  # noqa: SLF001

    assert exit_code == 2
    assert messages == [
        'Assembly dependency contracts error: Invalid dependencies in '
        'packages/di-effect-core/pyproject.toml.'
    ]
