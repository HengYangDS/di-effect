"""Tests for Temporal worker trigger helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_orchestration.workers.temporal.scheduling.triggers as triggers

# ============================================================================
# Tests
# ============================================================================


def test_build_trigger_policy_normalizes_event_only_policy() -> None:
    policy = triggers.build_trigger_policy(
        primary_trigger='event',
        periodic_role='batch',
        supports_periodic_schedule=False,
        periodic_justification='',
    )
    assert policy == {
        'primary_trigger': 'event',
        'periodic_role': 'none',
        'supports_periodic_schedule': False,
        'periodic_justification': 'event_primary_no_schedule',
    }


def test_build_invocation_context_uses_canonical_periodic_trigger() -> None:
    context = triggers.build_invocation_context(
        invocation_trigger='periodic',
        invocation_reason='',
    )
    assert context == {
        'invocation_trigger': 'periodic',
        'invocation_reason': 'scheduled_execution',
    }


def test_resolve_job_trigger_policy_for_hybrid_reconcile_job() -> None:
    policy = triggers.resolve_job_trigger_policy(job_name='single-agent-cycle')
    assert policy == {
        'primary_trigger': 'hybrid',
        'periodic_role': 'reconcile',
        'supports_periodic_schedule': True,
        'periodic_justification': 'event_gap_reconcile',
    }


def test_resolve_job_trigger_policy_for_manual_only_job() -> None:
    policy = triggers.resolve_job_trigger_policy(job_name='single-agent-cycle-once')
    assert policy == {
        'primary_trigger': 'manual',
        'periodic_role': 'none',
        'supports_periodic_schedule': False,
        'periodic_justification': 'manual_one_shot',
    }
