"""Tests for skill opportunity task projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.opportunity.skill_task_projection import build_skill_task_projection

# ============================================================================
# Tests
# ============================================================================


def test_build_skill_task_projection_routes_meta_evidence_to_portfolio_owner() -> None:
    payload = build_skill_task_projection(
        {
            'opportunities': [
                {
                    'id': 'candidate:meta:evaluate:meta_skill_evidence',
                    'skill': 'candidate:meta:evaluate',
                    'issue': 'meta_skill_evidence',
                    'severity': 50,
                    'evidence': (
                        '1 evidence source(s) mention meta-skill signal evaluate: '
                        'var/reports/hooks/pre-push.events.jsonl'
                    ),
                    'category': 'evidence_meta_skill',
                    'source_count': 1,
                    'sources': ['var/reports/hooks/pre-push.events.jsonl'],
                    'meta_skill_kind': 'evaluate',
                    'source_details': {
                        'var/reports/hooks/pre-push.events.jsonl': (
                            'budget_violations: policy_full=195.19s > budget=150.00s'
                        )
                    },
                }
            ]
        },
        provider='control_plane',
    )

    assert payload == {
        'version': 1,
        'provider': 'control_plane',
        'task_count': 1,
        'tasks': [
            {
                'id': 'skill-opportunity:candidate:meta:evaluate:meta_skill_evidence',
                'title': (
                    'di-effect-skill-portfolio-governance: evaluate meta-skill evidence (evaluate)'
                ),
                'provider': 'control_plane',
                'state': 'planned',
                'source_opportunity': 'candidate:meta:evaluate:meta_skill_evidence',
                'severity': 50,
                'evidence': (
                    '1 evidence source(s) mention meta-skill signal evaluate: '
                    'var/reports/hooks/pre-push.events.jsonl'
                ),
                'category': 'evidence_meta_skill',
                'source_count': 1,
                'owner_skill': 'di-effect-skill-portfolio-governance',
                'recommended_action': (
                    'Evaluate the existing skill portfolio proof, scanner, and evolution loop '
                    'before creating, splitting, or renaming skills.'
                ),
                'sources': ['var/reports/hooks/pre-push.events.jsonl'],
                'meta_skill_kind': 'evaluate',
                'source_details': {
                    'var/reports/hooks/pre-push.events.jsonl': (
                        'budget_violations: policy_full=195.19s > budget=150.00s'
                    )
                },
            }
        ],
    }
