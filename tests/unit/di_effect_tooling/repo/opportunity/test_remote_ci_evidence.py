"""Tests for remote CI skill-opportunity evidence parsing."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.opportunity.skill_evidence as skill_evidence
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


def test_skill_opportunity_report_routes_missing_current_public_ci_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    monkeypatch.setattr(
        skill_evidence,
        '_current_public_ref_shas',
        lambda _root: {
            'dev': '0644a556d3561f28600e96e54cc468c29d979218',
            'master': '0644a556d3561f28600e96e54cc468c29d979218',
        },
    )
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2144, "ref": "dev", '
            '"sha": "f7d2dc7bcc93e2560f0904f0f6511bd99a07c188", '
            '"status": "failed"}\n'
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2145, "ref": "master", '
            '"sha": "f7d2dc7bcc93e2560f0904f0f6511bd99a07c188", '
            '"status": "failed"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert len(rows) == 1
    assert rows[0]['skill'] == 'di-effect-ci-runtime-parity-diagnosis'
    assert rows[0]['issue'] == 'ci_runtime_residual_evidence'
    detail = rows[0]['source_details']['var/evidence/ci/remote-pipelines.events.jsonl']
    assert (
        'remote_ci_public_ref_success_missing: '
        'dev@0644a556d356 no_success_observation; '
        'master@0644a556d356 no_success_observation'
    ) in detail


def test_skill_opportunity_report_closes_current_public_ci_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    monkeypatch.setattr(
        skill_evidence,
        '_current_public_ref_shas',
        lambda _root: {
            'dev': '0644a556d3561f28600e96e54cc468c29d979218',
            'master': '0644a556d3561f28600e96e54cc468c29d979218',
        },
    )
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2146, "ref": "dev", '
            '"sha": "0644a556d3561f28600e96e54cc468c29d979218", '
            '"status": "success"}\n'
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2147, "ref": "master", '
            '"sha": "0644a556d3561f28600e96e54cc468c29d979218", '
            '"status": "success"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_current_public_ref_shas_uses_published_remote_tracking_refs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / '.git').write_text('gitdir: ../.git/worktrees/demo\n', encoding='utf-8')
    resolved_refs: list[str] = []

    def fake_git_ref_sha(_root: Path, ref: str) -> str | None:
        resolved_refs.append(ref)
        return {
            'origin/dev': 'dev-published-sha',
            'origin/master': 'master-published-sha',
        }.get(ref)

    monkeypatch.setattr(skill_evidence, '_git_ref_sha', fake_git_ref_sha)

    assert skill_evidence._current_public_ref_shas(tmp_path) == {
        'dev': 'dev-published-sha',
        'master': 'master-published-sha',
    }
    assert resolved_refs == ['origin/dev', 'origin/master']
