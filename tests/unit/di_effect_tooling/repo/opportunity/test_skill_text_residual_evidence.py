"""Tests for text-backed existing-skill residual evidence."""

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


def test_skill_opportunity_report_routes_vale_duplicate_output_to_quality_gate(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'Vale prose diagnostics appear twice in local policy output; repeated output needs triage.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': (
                'di-effect-quality-gate-triage:quality_gate_output_aggregation_residual_evidence'
            ),
            'skill': 'di-effect-quality-gate-triage',
            'issue': 'quality_gate_output_aggregation_residual_evidence',
            'severity': 35,
            'evidence': (
                '1 evidence source(s) mention quality-gate output aggregation residual: '
                'var/evidence/run-1/notes.md; source details: '
                'var/evidence/run-1/notes.md => '
                'matched=quality-gate-output:repeated output'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'source_details': {
                'var/evidence/run-1/notes.md': ('matched=quality-gate-output:repeated output')
            },
        }
    ]


def test_skill_opportunity_report_routes_gitlab_project_surface_to_infrastructure(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'GitLab project surface still shows Wiki missing and project status unverified.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': (
                'di-effect-repo-infrastructure-governance:gitlab_project_surface_residual_evidence'
            ),
            'skill': 'di-effect-repo-infrastructure-governance',
            'issue': 'gitlab_project_surface_residual_evidence',
            'severity': 35,
            'evidence': (
                '1 evidence source(s) mention GitLab project-surface residual: '
                'var/evidence/run-1/notes.md; source details: '
                'var/evidence/run-1/notes.md => '
                'matched=gitlab-project-surface:wiki:missing'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'source_details': {
                'var/evidence/run-1/notes.md': ('matched=gitlab-project-surface:wiki:missing')
            },
        }
    ]
