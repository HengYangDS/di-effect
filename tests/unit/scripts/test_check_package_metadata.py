"""Tests for scripts.checks.check_package_metadata."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.package_catalog import PackageRecord
from di_effect_tooling.repo.package_metadata_policy import PackageTopologyRecord
from scripts.checks import check_package_metadata as module

# ============================================================================
# Helpers
# ============================================================================


def _package_record(root: Path, directory_name: str, package_name: str) -> PackageRecord:
    """Return one minimal package record."""
    package_dir = root / 'packages' / directory_name
    pyproject_path = package_dir / 'pyproject.toml'
    project = {'name': package_name, 'version': '0.3.0'}
    return PackageRecord(
        name=package_name,
        directory=package_dir,
        pyproject_path=pyproject_path,
        project=project,
        data={'project': project},
    )


def _topology_record(
    name: str,
    *,
    track: str = 'capability',
    role: str = 'subject',
    disposition: str = 'keep',
    target: Optional[str] = None,
) -> PackageTopologyRecord:
    """Return one topology record for testing."""
    return PackageTopologyRecord(
        name=name,
        track=track,
        role=role,
        disposition=disposition,
        reason='test record',
        target=target,
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_emits_success_when_package_metadata_matches(monkeypatch, tmp_path: Path) -> None:
    messages = []
    package = _package_record(tmp_path, 'di-effect-tooling', module.CANONICAL_PACKAGE)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [package],  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(
        module,
        '_load_canonical_metadata',
        lambda packages, package_records: module._CanonicalMetadata(  # noqa: SLF001
            project=package.project,
            version='0.3.0',
            requires=None,
            license_value=None,
            readme_value=None,
            authors_value=(),
            build_value=((), None),
        ),
    )
    monkeypatch.setattr(
        module,
        'PACKAGE_TOPOLOGY_BY_NAME',
        {
            module.CANONICAL_PACKAGE: _topology_record(
                module.CANONICAL_PACKAGE,
                track='shared',
                role='kernel',
            )
        },
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Package metadata consistency passed.']


def test_main_emits_failure_report_when_canonical_metadata_is_missing(
    monkeypatch,
    tmp_path: Path,
) -> None:
    reports = []
    package = _package_record(tmp_path, 'di-effect-demo', 'di-effect-demo')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [package],  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    monkeypatch.setattr(
        module,
        'PACKAGE_TOPOLOGY_BY_NAME',
        {'di-effect-demo': _topology_record('di-effect-demo')},
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                module.CHECK_TITLE,
                issues=["Canonical package '{0}' not found.".format(module.CANONICAL_PACKAGE)],
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': module.CHECK_TITLE,
                'report_sections': reporting_module._check_failure_sections(  # noqa: SLF001
                    issues=["Canonical package '{0}' not found.".format(module.CANONICAL_PACKAGE)]
                ),
            },
        )
    ]


def test_main_returns_metadata_error_exit_code_when_package_catalog_load_fails(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: None,  # noqa: ARG005,SLF001
    )

    exit_code = module.main()

    assert exit_code == module.PACKAGE_METADATA_ERROR_EXIT_CODE


def test_main_emits_failure_report_when_fold_target_is_missing(
    monkeypatch,
    tmp_path: Path,
) -> None:
    reports = []
    canonical_package = _package_record(tmp_path, 'di-effect-core', module.CANONICAL_PACKAGE)
    folded_package = _package_record(tmp_path, 'di-effect-async', 'di-effect-async')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda title, *, root: [canonical_package, folded_package],  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(
        module,
        '_load_canonical_metadata',
        lambda packages, package_records: module._CanonicalMetadata(  # noqa: ARG005,SLF001
            project=canonical_package.project,
            version='0.3.0',
            requires=None,
            license_value=None,
            readme_value=None,
            authors_value=(),
            build_value=((), None),
        ),
    )
    monkeypatch.setattr(
        module,
        'PACKAGE_TOPOLOGY_BY_NAME',
        {
            module.CANONICAL_PACKAGE: _topology_record(
                module.CANONICAL_PACKAGE,
                track='shared',
                role='kernel',
            ),
            'di-effect-async': _topology_record(
                'di-effect-async',
                track='shared',
                role='kernel',
                disposition='fold',
                target='di-effect-missing',
            ),
        },
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                module.CHECK_TITLE,
                issues=["di-effect-async: fold target 'di-effect-missing' not found"],
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': module.CHECK_TITLE,
                'report_sections': reporting_module._check_failure_sections(  # noqa: SLF001
                    issues=["di-effect-async: fold target 'di-effect-missing' not found"]
                ),
            },
        )
    ]


def test_topology_mismatches_require_shared_kernel_canonical(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        'PACKAGE_TOPOLOGY_BY_NAME',
        {
            module.CANONICAL_PACKAGE: _topology_record(
                module.CANONICAL_PACKAGE,
                track='system',
                role='operations',
            )
        },
    )

    mismatches = module._topology_mismatches(  # noqa: SLF001
        {module.CANONICAL_PACKAGE: Path('packages/di-effect-core/pyproject.toml')}
    )

    assert mismatches == [
<<<<<<< HEAD
        "Canonical package 'di-effect-core' must have track \"shared\".",
        "Canonical package 'di-effect-core' must have role \"kernel\".",
||||||| cdf0a5b61
=======
        'Canonical package \'di-effect-core\' must have track "shared".',
        'Canonical package \'di-effect-core\' must have role "kernel".',
>>>>>>> dev
    ]
