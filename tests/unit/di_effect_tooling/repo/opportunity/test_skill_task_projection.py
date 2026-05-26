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
                    'id': 'di-effect-skill-portfolio-governance:meta_skill_evidence:evaluate',
                    'skill': 'di-effect-skill-portfolio-governance',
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
                'id': 'skill-opportunity:di-effect-skill-portfolio-governance:meta_skill_evidence:evaluate',
                'title': (
                    'di-effect-skill-portfolio-governance: evaluate meta-skill evidence (evaluate)'
                ),
                'provider': 'control_plane',
                'state': 'planned',
                'source_opportunity': 'di-effect-skill-portfolio-governance:meta_skill_evidence:evaluate',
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


def test_build_skill_task_projection_routes_existing_skill_evidence_to_that_skill() -> None:
    payload = build_skill_task_projection(
        {
            'opportunities': [
                {
                    'id': ('di-effect-ci-runtime-parity-diagnosis:ci_runtime_residual_evidence'),
                    'skill': 'di-effect-ci-runtime-parity-diagnosis',
                    'issue': 'ci_runtime_residual_evidence',
                    'severity': 40,
                    'evidence': (
                        '1 evidence source(s) mention ci-runtime-parity residual: '
                        'var/evidence/ci/remote-pipelines.events.jsonl'
                    ),
                    'category': 'evidence_existing_skill',
                    'source_count': 1,
                    'sources': ['var/evidence/ci/remote-pipelines.events.jsonl'],
                    'source_details': {
                        'var/evidence/ci/remote-pipelines.events.jsonl': (
                            'remote_ci_scheduler_residual: provider=gitlab; '
                            'pipeline_id=1997; status=created'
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
                'id': (
                    'skill-opportunity:di-effect-ci-runtime-parity-diagnosis:'
                    'ci_runtime_residual_evidence'
                ),
                'title': (
                    'di-effect-ci-runtime-parity-diagnosis: '
                    'resolve retained existing-skill evidence'
                ),
                'provider': 'control_plane',
                'state': 'planned',
                'source_opportunity': (
                    'di-effect-ci-runtime-parity-diagnosis:ci_runtime_residual_evidence'
                ),
                'severity': 40,
                'evidence': (
                    '1 evidence source(s) mention ci-runtime-parity residual: '
                    'var/evidence/ci/remote-pipelines.events.jsonl'
                ),
                'category': 'evidence_existing_skill',
                'source_count': 1,
                'owner_skill': 'di-effect-ci-runtime-parity-diagnosis',
                'recommended_action': (
                    'Patch the existing skill, proof, or owned mechanism named by the evidence '
                    'before creating a new skill.'
                ),
                'sources': ['var/evidence/ci/remote-pipelines.events.jsonl'],
                'source_details': {
                    'var/evidence/ci/remote-pipelines.events.jsonl': (
                        'remote_ci_scheduler_residual: provider=gitlab; '
                        'pipeline_id=1997; status=created'
                    )
                },
            }
        ],
    }
