"""Tests for remote CI evidence closeout semantics."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from tests.unit.di_effect_tooling.repo.opportunity.skill_evidence_fixtures import write_demo_skill
from tests.unit.di_effect_tooling.repo.opportunity.skill_evidence_fixtures import (
    write_skill_contract,
)

# ============================================================================
# Tests
# ============================================================================


def test_skill_opportunity_report_closes_scheduler_residual_from_captured_gitlab_success(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2008, "ref": "master", "status": "created", '
            '"created_at": "2026-05-25T14:17:12.117Z", '
            '"observed_at": "2026-05-25T14:24:28Z"}\n'
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2038, "ref": "master", "status": "success", '
            '"sha": "30dcfaba29d11c2734c3d04c99d7cad0278cec9b", '
            '"observed_at": "2026-05-26T14:00:00Z", '
            '"recovered_status": "success"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []
