"""Tests for remote CI skill-opportunity evidence parsing."""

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


def test_skill_opportunity_report_keeps_unrelated_remote_ci_runtime_residual(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_job_observation", "provider": "gitlab", '
            '"pipeline_id": 2010, "job_id": 16136, "job_name": "policy", '
            '"ref": "dev", "sha": "b87e9ebbcec915c91625051598429fc3fd753be1", '
            '"status": "failed", "failure_category": "dependency_fetch"}\n'
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2064, "ref": "master", '
            '"sha": "fbd532aea744b0b20b1353c75a6054956b6ee21a", '
            '"status": "success"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert len(rows) == 1
    assert rows[0]['skill'] == 'di-effect-ci-runtime-parity-diagnosis'
    detail = rows[0]['source_details']['var/evidence/ci/remote-pipelines.events.jsonl']
    assert 'remote_ci_runtime_residual: provider=gitlab; pipeline_id=2010' in detail
    assert 'job_id=16136' in detail
    assert 'failure_category=dependency_fetch' in detail
