"""Tests for Temporal managed-job registry facts."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_orchestration.workers.temporal.registry as registry

# ============================================================================
# Tests
# ============================================================================


def test_registry_exposes_known_and_unsupported_job_sets() -> None:
    assert 'single-agent-cycle' in registry.KNOWN_JOB_NAMES
    assert 'single-agent-cycle-reconcile' in registry.INTERNAL_JOB_NAMES
    assert 'single-agent-cycle-reconcile' not in registry.KNOWN_JOB_NAMES
    assert 'single-agent-cycle-once' in registry.UNSUPPORTED_JOB_NAMES
    assert registry.JOB_RECONCILE_WORKFLOW_NAMES['single-agent-cycle'] == (
        'di-effect.single-agent-cycle-reconcile'
    )
    assert registry.JOB_TEMPORAL_CONTRACTS['single-agent-cycle-reconcile']['activity_name'] == (
        'di-effect.reconcile_single_agent_cycle'
    )


def test_default_periodic_jobs_are_subset_of_known_jobs() -> None:
    assert set(registry.DEFAULT_PERIODIC_JOB_NAMES).issubset(set(registry.KNOWN_JOB_NAMES))
    assert 'learning-tune' in registry.DEFAULT_PERIODIC_JOB_NAMES
