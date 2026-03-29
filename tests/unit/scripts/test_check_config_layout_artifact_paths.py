"""Tests for config-layout artifact path literal checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_config_layout

# ============================================================================
# Tests
# ============================================================================


def test_check_openspec_artifact_path_literals_reports_hardcoded_literal(tmp_path: Path) -> None:
    script_path = tmp_path / 'scripts' / 'run' / 'run_spec_toolchain_probe.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/openspec/spec_toolchain_probe.live.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_openspec_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'OpenSpec artifact path literal should use di_effect_tooling.repo.openspec_artifact_defaults constants'
        in issue
        and 'scripts/run/run_spec_toolchain_probe.py:1' in issue
        for issue in issues
    )


def test_check_openspec_artifact_path_literals_allows_ssot_module(tmp_path: Path) -> None:
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'openspec_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        "OPENSPEC_ARTIFACTS_ROOT = 'var/artifacts/openspec'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_openspec_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_handoff_artifact_path_literals_reports_hardcoded_literal(tmp_path: Path) -> None:
    script_path = tmp_path / 'scripts' / 'checks' / 'check_handoff_recovery_contract.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        "OUTPUT = 'var/artifacts/handoffs/recovery_contract.json'\n",
        encoding='utf-8',
    )

    issues = check_config_layout._check_handoff_artifact_path_literals(tmp_path)  # noqa: SLF001
    assert any(
        'Handoff artifact path literal should use di_effect_tooling.repo.collaboration_artifact_defaults constants'
        in issue
        and 'scripts/checks/check_handoff_recovery_contract.py:1' in issue
        for issue in issues
    )


def test_check_agentic_compliance_maintenance_artifact_path_literals_report_literals(
    tmp_path: Path,
) -> None:
    script_path = tmp_path / 'scripts' / 'maintenance' / 'sample.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(
        '\n'.join(
            [
                "A = 'var/artifacts/agentic/visualizer/dashboard.json'",
                "B = 'var/artifacts/compliance/collaboration-hardening.json'",
                "C = 'var/artifacts/maintenance/style_opportunities.json'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    agentic_issues = check_config_layout._check_agentic_artifact_path_literals(tmp_path)  # noqa: SLF001
    compliance_issues = check_config_layout._check_compliance_artifact_path_literals(  # noqa: SLF001
        tmp_path
    )
    maintenance_issues = check_config_layout._check_maintenance_artifact_path_literals(  # noqa: SLF001
        tmp_path
    )

    assert any('Agentic artifact path literal should use' in issue for issue in agentic_issues)
    assert any(
        'Compliance artifact path literal should use' in issue for issue in compliance_issues
    )
    assert any(
        'Maintenance artifact path literal should use' in issue for issue in maintenance_issues
    )


def test_check_collaboration_artifact_path_literals_allow_ssot_module(tmp_path: Path) -> None:
    defaults_module = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'collaboration_artifact_defaults.py'
    )
    defaults_module.parent.mkdir(parents=True, exist_ok=True)
    defaults_module.write_text(
        '\n'.join(
            [
                "HANDOFFS_ARTIFACTS_ROOT = 'var/artifacts/handoffs'",
                "AGENTIC_ARTIFACTS_ROOT = 'var/artifacts/agentic'",
                "COMPLIANCE_ARTIFACTS_ROOT = 'var/artifacts/compliance'",
                "MAINTENANCE_ARTIFACTS_ROOT = 'var/artifacts/maintenance'",
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    assert check_config_layout._check_handoff_artifact_path_literals(tmp_path) == []  # noqa: SLF001
    assert check_config_layout._check_agentic_artifact_path_literals(tmp_path) == []  # noqa: SLF001
    assert check_config_layout._check_compliance_artifact_path_literals(tmp_path) == []  # noqa: SLF001
    assert check_config_layout._check_maintenance_artifact_path_literals(tmp_path) == []  # noqa: SLF001
