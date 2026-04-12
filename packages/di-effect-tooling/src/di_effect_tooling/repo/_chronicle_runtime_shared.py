"""Shared chronicle runtime constants."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_PRESERVE_EMPTY_FIELDS
from di_effect_contracts.repo.transition_capsule import TRANSITION_CAPSULE_FIELDS

# ============================================================================
# Public Constants
# ============================================================================

CHRONICLE_PATH_DEFAULT = 'var/system/chronicle.jsonl'
CHRONICLE_JSONL_REL = Path(CHRONICLE_PATH_DEFAULT)
CHRONICLE_TAO_REF = 'system/tao.md'
CHRONICLE_SUCCESS_ESCAPE_DISTANCE = 0
CHRONICLE_FAILURE_ESCAPE_DISTANCE = 3

_CHRONICLE_SUCCESS_JUDGMENT = 'success'
_CLAIM_TRANSITION_TYPE = 'claim'
_TRANSITION_LOADED_FIELDS = (
    'task_id',
    'status',
    'title',
    'task_branch',
    'goal',
    'scope',
    'priority',
    'reason',
    'message',
    'kind',
    'responsible_agent_id',
    'commit_type',
    'acceptance',
    'risk_budget',
    *TASK_KERNEL_METADATA_FIELDS,
    'depends_on_task_ids',
    'context_refs',
    'files',
    'shared_files',
    'shared_file_owner_task_id',
    'commit_cadence_minutes',
    'handoff_json_ref',
    'related_task_ids',
    'refs',
    'ttl_minutes',
    'checkout_root',
    'checkout_branch',
    'checkout_kind',
    'primary_root',
    'primary_expected_branch',
    'primary_matches_expected',
    'expected_checkout_root',
    'execution_id',
    'execution_disposition',
    'worktree_root',
    'branch',
    'checkout_role',
    'expected_primary_branch',
    'evidence_tag',
    'inscription_refs',
    'paths',
)
_TRANSITION_PRESERVE_EMPTY_FIELDS = tuple(TASK_KERNEL_METADATA_PRESERVE_EMPTY_FIELDS)
_TRANSITION_CHRONICLE_INDEX_FIELDS = (
    'agent',
    'task_id',
    'task_branch',
    'title',
    'goal',
    'scope',
    'priority',
    'reason',
    'message',
    'responsible_agent_id',
    *TASK_KERNEL_METADATA_FIELDS,
    'result',
    'evidence_tag',
)
_TRANSITION_CAPSULE_FIELD_SET = frozenset(TRANSITION_CAPSULE_FIELDS)
_TRANSITION_CONTINUITY_TRIGGER_FIELDS = frozenset(
    (
        'execution_id',
        'execution_disposition',
        'checkout_root',
        'checkout_branch',
        'checkout_kind',
        'primary_root',
        'primary_expected_branch',
        'expected_checkout_root',
        'last_step',
        'next_action',
        'rollback_hint',
        'blockers',
        'work_items',
        'in_progress',
        'spec_refs',
        'evidence_refs',
        'recovery_commands',
    )
)
