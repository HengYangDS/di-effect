"""Tests for shared diagnostic-report kernels."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.process.diagnostics as module
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_resolve_diagnostic_report_maps_issue_count_and_exit_code() -> None:
    report = module.resolve_diagnostic_report(
        {'summary': {'status': 'blocked'}},
        issues=['missing env', 'probe failed'],
    )

    assert report.payload == {'summary': {'status': 'blocked'}}
    assert report.status == 'blocked'
    assert report.issue_count == 2
    assert report.exit_code == 1
    assert report.output_path is None


def test_write_diagnostic_report_persists_payload_when_output_is_configured(tmp_path: Path) -> None:
    report = module.write_diagnostic_report(
        root=tmp_path,
        output_json='var/artifacts/work_tracking/report.json',
        payload={'summary': {'status': 'pass'}},
        issues=[],
    )

    assert report.status == 'pass'
    assert report.issue_count == 0
    assert report.exit_code == 0
    assert report.output_path == tmp_path / 'var/artifacts/work_tracking/report.json'
    assert load_json_mapping_file(report.output_path) == {'summary': {'status': 'pass'}}


def test_write_diagnostic_report_skips_persist_when_output_is_blank(tmp_path: Path) -> None:
    report = module.write_diagnostic_report(
        root=tmp_path,
        output_json='',
        payload={'summary': {'status': 'blocked'}},
        issues=['x'],
    )

    assert report.status == 'blocked'
    assert report.issue_count == 1
    assert report.exit_code == 1
    assert report.output_path is None
