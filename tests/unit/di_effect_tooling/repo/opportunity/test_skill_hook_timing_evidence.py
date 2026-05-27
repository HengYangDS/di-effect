"""Tests for hook timing backed skill opportunity evidence."""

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


def test_skill_opportunity_report_enriches_hook_timing_with_policy_detail(
    tmp_path: Path,
) -> None:
    """Hook timing residuals include matching policy timing context."""
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": true, '
            '"budget_violations": ["policy_full=172.49s > budget=150.00s"], '
            '"stage_seconds": {"policy_full": 172.49}}\n'
        ),
        encoding='utf-8',
    )
    quality_root = tmp_path / 'var' / 'reports' / 'quality'
    quality_root.mkdir(parents=True)
    (quality_root / 'policy-step-timings.jsonl').write_text(
        (
            '{"event": "policy_timing", "policy_mode": "full", "run_shape": "full", '
            '"changed_only": false, "wall_seconds": 171.46, "cached_steps": 8, '
            '"step_count": 169, "executed_steps": 161, "slowest_executed": ['
            '{"label": "Check command literals", "seconds": 14.725}, '
            '{"label": "Check text boundary usage", "seconds": 13.228}, '
            '{"label": "Check module dependency contracts", "seconds": 13.195}, '
            '{"label": "Audit strict quality profiles", "seconds": 12.987}'
            '], "slowest_cached": ['
            '{"label": "Check portability imports", "seconds": 8.833}, '
            '{"label": "Check python portability authority", "seconds": 8.831}, '
            '{"label": "Check package import contracts", "seconds": 8.119}, '
            '{"label": "Check module dependency contracts", "seconds": 8.075}'
            ']}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': ('di-effect-quality-gate-triage:quality_gate_timing_residual_evidence'),
            'skill': 'di-effect-quality-gate-triage',
            'issue': 'quality_gate_timing_residual_evidence',
            'severity': 40,
            'evidence': (
                '1 evidence source(s) mention quality-gate timing residual: '
                'var/reports/hooks/pre-push.events.jsonl; source details: '
                'var/reports/hooks/pre-push.events.jsonl => budget_violations: '
                'policy_full=172.49s > budget=150.00s; policy_timing: '
                'wall=171.46s; cache=8/169 (4.7%); executed=161; slowest='
                'Check command literals 14.72s, Check text boundary usage 13.23s, '
                'Check module dependency contracts 13.20s; slowest_cached='
                'Check portability imports 8.83s, Check python portability authority 8.83s, '
                'Check package import contracts 8.12s'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/reports/hooks/pre-push.events.jsonl'],
            'source_details': {
                'var/reports/hooks/pre-push.events.jsonl': (
                    'budget_violations: policy_full=172.49s > budget=150.00s; '
                    'policy_timing: wall=171.46s; cache=8/169 (4.7%); executed=161; '
                    'slowest=Check command literals 14.72s, Check text boundary usage '
                    '13.23s, Check module dependency contracts 13.20s; '
                    'slowest_cached=Check portability imports 8.83s, '
                    'Check python portability authority 8.83s, Check package import contracts '
                    '8.12s'
                )
            },
        }
    ]


def test_skill_opportunity_report_ignores_unmatched_policy_timing_detail(
    tmp_path: Path,
) -> None:
    """Stale policy timing rows do not explain a hook timing overrun."""
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": true, '
            '"budget_violations": ["policy_full=172.49s > budget=150.00s"], '
            '"stage_seconds": {"policy_full": 172.49}}\n'
        ),
        encoding='utf-8',
    )
    quality_root = tmp_path / 'var' / 'reports' / 'quality'
    quality_root.mkdir(parents=True)
    (quality_root / 'policy-step-timings.jsonl').write_text(
        (
            '{"event": "policy_timing", "policy_mode": "full", "run_shape": "full", '
            '"changed_only": false, "wall_seconds": 60.0, "cached_steps": 0, '
            '"step_count": 1, "executed_steps": 1, "slowest_executed": ['
            '{"label": "Stale row", "seconds": 60.0}]}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows[0]['source_details'] == {
        'var/reports/hooks/pre-push.events.jsonl': (
            'budget_violations: policy_full=172.49s > budget=150.00s'
        )
    }


def test_skill_opportunity_report_keeps_policy_residual_after_fast_path_clean_row(
    tmp_path: Path,
) -> None:
    """A skipped policy_full stage does not prove a policy_full residual closed."""
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": true, '
            '"budget_violations": ["policy_full=172.49s > budget=150.00s"], '
            '"stage_seconds": {"policy_full": 172.49, "total": 176.11}}\n'
            '{"event": "pre_push_hook", "budget_exceeded": false, '
            '"budget_violations": [], '
            '"stage_seconds": {"policy_full": 0.0, "serial_steps": 1.4, "total": 3.0}}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert len(rows) == 1
    row = rows[0]
    assert row['id'] == 'di-effect-quality-gate-triage:quality_gate_timing_residual_evidence'
    assert row['skill'] == 'di-effect-quality-gate-triage'
    assert row['issue'] == 'quality_gate_timing_residual_evidence'
    assert row['source_details'] == {
        'var/reports/hooks/pre-push.events.jsonl': (
            'budget_violations: policy_full=172.49s > budget=150.00s'
        )
    }


def test_skill_opportunity_report_closes_policy_residual_after_matching_stage_clean_row(
    tmp_path: Path,
) -> None:
    """A clean policy_full row closes an earlier policy_full residual."""
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": true, '
            '"budget_violations": ["policy_full=172.49s > budget=150.00s"], '
            '"stage_seconds": {"policy_full": 172.49, "total": 176.11}}\n'
            '{"event": "pre_push_hook", "budget_exceeded": false, '
            '"budget_violations": [], '
            '"stage_seconds": {"policy_full": 120.0, "serial_steps": 1.3, "total": 123.0}}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []
