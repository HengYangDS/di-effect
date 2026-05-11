"""Tests for shared persisted JSON report kernels."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.process.json_report as module
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_write_json_report_persists_payload_and_returns_result(tmp_path: Path) -> None:
    report = module.write_json_report(
        root=tmp_path,
        output_json='var/artifacts/work_tracking/sync.json',
        payload={'summary': {'status': 'pass'}},
        status='pass',
        exit_code=0,
    )

    assert report.status == 'pass'
    assert report.exit_code == 0
    assert report.output_path == tmp_path / 'var/artifacts/work_tracking/sync.json'
    assert load_json_mapping_file(report.output_path) == {'summary': {'status': 'pass'}}
