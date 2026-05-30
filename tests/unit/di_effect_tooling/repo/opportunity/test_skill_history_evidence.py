"""Tests for bounded skill opportunity history evidence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.opportunity.cli.command as opportunity_command
from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._json import write_json_document_file
from tests.unit.di_effect_tooling.repo.opportunity.skill_evidence_fixtures import write_demo_skill
from tests.unit.di_effect_tooling.repo.opportunity.skill_evidence_fixtures import (
    write_skill_contract,
)

# ============================================================================
# Tests
# ============================================================================


def test_skill_scan_runner_prunes_history_snapshots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    history_root = tmp_path / 'var' / 'artifacts' / 'skills' / 'history'
    for index in range(22):
        write_json_document_file(
            history_root / f'opportunities_20200101_0000{index:02d}.json',
            {'index': index},
            ensure_parent=True,
        )
    monkeypatch.setattr(opportunity_command, 'repo_root', lambda: tmp_path)

    exit_code = opportunity_command._run_skill_scan(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/opportunities.json'),
            markdown_output=Path('var/artifacts/skills/opportunities.md'),
            check=False,
        )
    )

    history_files = sorted(history_root.glob('opportunities_*.json'))
    assert exit_code == 0
    assert len(history_files) == 20
    assert not (history_root / 'opportunities_20200101_000000.json').exists()


def test_skill_opportunity_report_reads_recent_history_snapshots_only(tmp_path: Path) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    history_root = tmp_path / 'var' / 'artifacts' / 'skills' / 'history'
    for index in range(25):
        note = 'routine skill report'
        if index == 0:
            note = 'User correction: missing skill: release-orchestration.'
        if index == 24:
            note = 'new skill discovery still has gaps'
        write_json_document_file(
            history_root / f'opportunities_20200101_0000{index:02d}.json',
            {'note': note},
            ensure_parent=True,
        )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['meta_skill_evidence']
    assert rows[0]['sources'] == ['var/artifacts/skills/history/opportunities_20200101_000024.json']


def test_skill_history_does_not_replay_existing_skill_residual_rows(tmp_path: Path) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    history_root = tmp_path / 'var' / 'artifacts' / 'skills' / 'history'
    write_json_document_file(
        history_root / 'opportunities_20200101_000001.json',
        {
            'opportunities': [
                {
                    'category': 'evidence_existing_skill',
                    'issue': 'gitlab_project_surface_residual_evidence',
                    'evidence': (
                        '1 evidence source(s) mention GitLab project-surface residual: '
                        'var/evidence/run-1/notes.md; source details: '
                        'var/evidence/run-1/notes.md => '
                        'matched=gitlab-project-surface:changelog:missing'
                    ),
                }
            ]
        },
        ensure_parent=True,
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []
