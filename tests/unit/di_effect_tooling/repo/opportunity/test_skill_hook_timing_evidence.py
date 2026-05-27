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
            'id': 'di-effect-skill-portfolio-governance:meta_skill_evidence:evaluate',
            'skill': 'di-effect-skill-portfolio-governance',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal evaluate: '
                'var/reports/hooks/pre-push.events.jsonl; source details: '
                'var/reports/hooks/pre-push.events.jsonl => budget_violations: '
                'policy_full=172.49s > budget=150.00s; policy_timing: '
                'wall=171.46s; cache=8/169 (4.7%); executed=161; slowest='
                'Check command literals 14.72s, Check text boundary usage 13.23s, '
                'Check module dependency contracts 13.20s; slowest_cached='
                'Check portability imports 8.83s, Check python portability authority 8.83s, '
                'Check package import contracts 8.12s'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/reports/hooks/pre-push.events.jsonl'],
            'meta_skill_kind': 'evaluate',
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
