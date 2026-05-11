"""Tests for Temporal worker naming helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_orchestration.workers.temporal.naming as naming

# ============================================================================
# Tests
# ============================================================================


def test_normalize_job_name_alias() -> None:
    assert naming.normalize_job_name('learning_tune') == 'learning-tune'
    assert naming.normalize_job_name('single-agent-cycle') == 'single-agent-cycle'


def test_resolve_schedule_workflow_name_template() -> None:
    resolved = naming.resolve_schedule_workflow_name(
        template='di-effect.{job_name}',
        job_name='opportunity_discovery',
    )
    assert resolved == 'di-effect.opportunity-discovery'


def test_workflow_id_helpers_and_reconcile_name() -> None:
    assert naming.build_managed_workflow_id('di-effect-autonomy-single-agent-cycle') == (
        'di-effect-autonomy-single-agent-cycle-workflow'
    )
    assert naming.build_reconcile_workflow_id('di-effect-autonomy-single-agent-cycle') == (
        'di-effect-autonomy-single-agent-cycle-reconcile'
    )
    assert naming.resolve_reconcile_workflow_name(job_name='single_agent_cycle') == (
        'di-effect.single-agent-cycle-reconcile'
    )
