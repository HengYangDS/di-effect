"""Temporal managed-job registry facts.

Responsibility: own canonical job registry metadata and derived constant surfaces.
Usage: imported by temporal worker helpers that need registry-backed facts.
Boundary: static registry facts only; no runtime payload building.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Tuple
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

_JOB_REGISTRY: Tuple[Tuple[str, Dict[str, object]], ...] = (
    (
        'single-agent-cycle',
        {
            'listed': 'known',
            'default_enabled': True,
            'workflow_name': 'di-effect.single-agent-cycle',
            'reconcile_workflow_name': 'di-effect.single-agent-cycle-reconcile',
            'metadata': {
                'lane': 'delivery',
                'purpose': 'Run architect+executor+verifier+governor delivery loop.',
                'domain': 'autonomy_delivery',
            },
            'trigger_policy': {
                'primary_trigger': 'hybrid',
                'periodic_role': 'reconcile',
                'supports_periodic_schedule': True,
                'periodic_justification': 'event_gap_reconcile',
            },
            'temporal_contract': {
                'activity_name': 'di-effect.run_shell_command',
                'retry': {
                    'initial_interval_seconds': 120,
                    'backoff_coefficient': 2.0,
                    'maximum_interval_seconds': 900,
                    'maximum_attempts': 1,
                    'non_retryable_error_types': ['NonRetryableCommandFailure'],
                },
                'workflow_execution_timeout_seconds': 21600,
                'workflow_idle_timeout_seconds': 300,
                'workflow_max_lanes_per_run': 8,
                'run_timeout_padding_seconds': 600,
                'task_timeout_seconds': 120,
            },
        },
    ),
    (
        'opportunity-discovery',
        {
            'listed': 'known',
            'default_enabled': True,
            'workflow_name': 'di-effect.opportunity-discovery',
            'metadata': {
                'lane': 'discovery',
                'purpose': 'Discover refactor and skill opportunities.',
                'domain': 'autonomy_discovery',
            },
            'trigger_policy': {
                'primary_trigger': 'hybrid',
                'periodic_role': 'batch',
                'supports_periodic_schedule': True,
                'periodic_justification': 'artifact_backlog_refresh',
            },
            'temporal_contract': {
                'activity_name': 'di-effect.run_shell_command',
                'retry': {
                    'initial_interval_seconds': 45,
                    'backoff_coefficient': 2.0,
                    'maximum_interval_seconds': 300,
                    'maximum_attempts': 3,
                    'non_retryable_error_types': ['NonRetryableCommandFailure'],
                },
                'run_timeout_padding_seconds': 240,
                'task_timeout_seconds': 90,
            },
        },
    ),
    (
        'single-agent-cycle-reconcile',
        {
            'listed': 'internal',
            'default_enabled': False,
            'workflow_name': 'di-effect.single-agent-cycle-reconcile',
            'metadata': {
                'lane': 'control',
                'purpose': 'Reconcile one periodic tick into the long-lived single-agent cycle.',
                'domain': 'autonomy_delivery_control',
            },
            'trigger_policy': {
                'primary_trigger': 'periodic',
                'periodic_role': 'reconcile',
                'supports_periodic_schedule': False,
                'periodic_justification': 'event_gap_reconcile',
            },
            'temporal_contract': {
                'activity_name': 'di-effect.reconcile_single_agent_cycle',
                'activity_timeout_seconds': 60,
                'retry': {
                    'initial_interval_seconds': 15,
                    'backoff_coefficient': 2.0,
                    'maximum_interval_seconds': 60,
                    'maximum_attempts': 3,
                    'non_retryable_error_types': ['NonRetryableCommandFailure'],
                },
                'workflow_execution_timeout_seconds': 300,
                'run_timeout_seconds': 300,
                'task_timeout_seconds': 30,
            },
        },
    ),
    (
        'learning-tune',
        {
            'listed': 'known',
            'default_enabled': True,
            'workflow_name': 'di-effect.learning-tune',
            'metadata': {
                'lane': 'learning',
                'purpose': 'Tune skill/refactor opportunity model weights.',
                'domain': 'autonomy_learning',
            },
            'trigger_policy': {
                'primary_trigger': 'periodic',
                'periodic_role': 'batch',
                'supports_periodic_schedule': True,
                'periodic_justification': 'batched_signal_aggregation',
            },
            'temporal_contract': {
                'activity_name': 'di-effect.run_shell_command',
                'retry': {
                    'initial_interval_seconds': 30,
                    'backoff_coefficient': 2.0,
                    'maximum_interval_seconds': 180,
                    'maximum_attempts': 3,
                    'non_retryable_error_types': ['NonRetryableCommandFailure'],
                },
                'run_timeout_padding_seconds': 180,
                'task_timeout_seconds': 60,
            },
        },
    ),
    (
        'learning-ingest',
        {
            'listed': 'known',
            'default_enabled': True,
            'workflow_name': 'di-effect.learning-ingest',
            'metadata': {
                'lane': 'learning',
                'purpose': 'Ingest external knowledge into autonomy memory.',
                'domain': 'autonomy_learning',
            },
            'trigger_policy': {
                'primary_trigger': 'periodic',
                'periodic_role': 'polling',
                'supports_periodic_schedule': True,
                'periodic_justification': 'external_source_polling',
            },
            'temporal_contract': {
                'activity_name': 'di-effect.run_shell_command',
                'retry': {
                    'initial_interval_seconds': 30,
                    'backoff_coefficient': 2.0,
                    'maximum_interval_seconds': 180,
                    'maximum_attempts': 3,
                    'non_retryable_error_types': ['NonRetryableCommandFailure'],
                },
                'run_timeout_padding_seconds': 180,
                'task_timeout_seconds': 60,
            },
        },
    ),
    (
        'learning-memory-maintenance',
        {
            'listed': 'known',
            'default_enabled': True,
            'workflow_name': 'di-effect.learning-memory-maintenance',
            'metadata': {
                'lane': 'learning',
                'purpose': 'Run autonomy memory retention and compaction.',
                'domain': 'autonomy_learning',
            },
            'trigger_policy': {
                'primary_trigger': 'periodic',
                'periodic_role': 'maintenance',
                'supports_periodic_schedule': True,
                'periodic_justification': 'state_retention_maintenance',
            },
            'temporal_contract': {
                'activity_name': 'di-effect.run_shell_command',
                'retry': {
                    'initial_interval_seconds': 30,
                    'backoff_coefficient': 2.0,
                    'maximum_interval_seconds': 180,
                    'maximum_attempts': 3,
                    'non_retryable_error_types': ['NonRetryableCommandFailure'],
                },
                'run_timeout_padding_seconds': 180,
                'task_timeout_seconds': 60,
            },
        },
    ),
    (
        'single-agent-cycle-once',
        {
            'listed': 'unsupported',
            'default_enabled': False,
            'trigger_policy': {
                'primary_trigger': 'manual',
                'periodic_role': 'none',
                'supports_periodic_schedule': False,
                'periodic_justification': 'manual_one_shot',
            },
        },
    ),
)
KNOWN_JOB_NAMES = tuple(
    name for name, payload in _JOB_REGISTRY if str(payload.get('listed') or '') == 'known'
)
UNSUPPORTED_JOB_NAMES = tuple(
    name for name, payload in _JOB_REGISTRY if str(payload.get('listed') or '') == 'unsupported'
)
INTERNAL_JOB_NAMES = tuple(
    name for name, payload in _JOB_REGISTRY if str(payload.get('listed') or '') == 'internal'
)
DEFAULT_PERIODIC_JOB_NAMES = tuple(
    name
    for name, payload in _JOB_REGISTRY
    if str(payload.get('listed') or '') == 'known'
    and bool(payload.get('default_enabled'))
    and bool(
        cast(Dict[str, object], payload.get('trigger_policy') or {}).get(
            'supports_periodic_schedule'
        )
    )
)
DEFAULT_ENABLED_JOB_NAMES = DEFAULT_PERIODIC_JOB_NAMES
JOB_WORKFLOW_NAMES = {
    name: str(payload.get('workflow_name') or '')
    for name, payload in _JOB_REGISTRY
    if str(payload.get('workflow_name') or '').strip()
}
JOB_RECONCILE_WORKFLOW_NAMES = {
    name: str(payload.get('reconcile_workflow_name') or '')
    for name, payload in _JOB_REGISTRY
    if str(payload.get('reconcile_workflow_name') or '').strip()
}
JOB_METADATA = {
    name: cast(Dict[str, object], payload.get('metadata') or {})
    for name, payload in _JOB_REGISTRY
    if isinstance(payload.get('metadata'), dict)
}
JOB_TRIGGER_POLICIES = {
    name: cast(Dict[str, object], payload.get('trigger_policy') or {})
    for name, payload in _JOB_REGISTRY
    if isinstance(payload.get('trigger_policy'), dict)
}
JOB_TEMPORAL_CONTRACTS = {
    name: cast(Dict[str, object], payload.get('temporal_contract') or {})
    for name, payload in _JOB_REGISTRY
    if isinstance(payload.get('temporal_contract'), dict)
}
