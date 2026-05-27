"""Tests for Chronicle-backed skill opportunity evidence mining."""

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


def test_skill_opportunity_report_mines_chronicle_discovery_gap_as_evaluate(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True)
    chronicle_path.write_text(
        (
            '{"type": "kernel.chronicle", "entry_kind": "transition", '
            '"payload": {"message": "新skills发现仍然有缺口; self-discovery needs proof."}}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'di-effect-skill-portfolio-governance:meta_skill_evidence:evaluate',
            'skill': 'di-effect-skill-portfolio-governance',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal evaluate: '
                'var/system/chronicle.jsonl; source details: '
                'var/system/chronicle.jsonl => matched=self-discovery'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/system/chronicle.jsonl'],
            'meta_skill_kind': 'evaluate',
            'source_details': {'var/system/chronicle.jsonl': 'matched=self-discovery'},
        }
    ]


def test_skill_opportunity_report_mines_chronicle_missing_skill_candidate(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-demo')
    write_skill_contract(tmp_path, skill_name='di-effect-demo')
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True)
    chronicle_path.write_text(
        (
            '{"type": "kernel.chronicle", "entry_kind": "transition", '
            '"notes": "User correction: missing skill: release-orchestration."}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:di-effect-release-orchestration:unmapped_skill_invocation',
            'skill': 'candidate:di-effect-release-orchestration',
            'issue': 'unmapped_skill_invocation',
            'severity': 45,
            'evidence': (
                '1 evidence source(s) mention unknown skill '
                '$di-effect-release-orchestration: var/system/chronicle.jsonl'
            ),
            'category': 'evidence_new_skill',
            'source_count': 1,
            'sources': ['var/system/chronicle.jsonl'],
        }
    ]


def test_skill_opportunity_report_mines_chronicle_singular_note_field(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-demo')
    write_skill_contract(tmp_path, skill_name='di-effect-demo')
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True)
    chronicle_path.write_text(
        (
            '{"type": "kernel.chronicle", "entry_kind": "transition", '
            '"payload": {"note": "User correction: missing skill: release-orchestration."}}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:di-effect-release-orchestration:unmapped_skill_invocation',
            'skill': 'candidate:di-effect-release-orchestration',
            'issue': 'unmapped_skill_invocation',
            'severity': 45,
            'evidence': (
                '1 evidence source(s) mention unknown skill '
                '$di-effect-release-orchestration: var/system/chronicle.jsonl'
            ),
            'category': 'evidence_new_skill',
            'source_count': 1,
            'sources': ['var/system/chronicle.jsonl'],
        }
    ]


def test_skill_opportunity_report_uses_bounded_chronicle_tail(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path, skill_name='di-effect-demo')
    write_skill_contract(tmp_path, skill_name='di-effect-demo')
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True)
    stale_signal = (
        '{"type": "kernel.chronicle", "entry_kind": "transition", '
        '"notes": "User correction: missing skill: stale-archaeology."}\n'
    )
    filler = ''.join(
        '{"type": "kernel.chronicle", "entry_kind": "transition", '
        f'"message": "routine closeout {index}"}}\n'
        for index in range(205)
    )
    chronicle_path.write_text(stale_signal + filler, encoding='utf-8')

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []
