"""Chronicle transition projection helpers.

Responsibility: project chronicle transition payloads into normalized transition and task-kernel metadata views.
Usage: import from chronicle row helpers, reporting surfaces, and maintenance scripts that need transition-aware chronicle access.
Boundary: transition projection only; generic chronicle row helpers stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_tokens
from di_effect_contracts.repo.payloads.access import mapping_copy
from di_effect_contracts.repo.payloads.access import payload_mapping
from di_effect_contracts.repo.transitions.contract.build import build_transition_contract_id
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_contracts.repo.transitions.contract.queries import (
    transition_contract_any_compaction_required,
)
from di_effect_contracts.repo.transitions.contract.queries import transition_contract_value_tokens

# ============================================================================
# Public API
# ============================================================================


def chronicle_transition_contract_rows(row: Dict[str, object]) -> List[Dict[str, object]]:
    """Return normalized transition contract rows carried by one chronicle row."""
    transitions = row.get('transitions')
    if not isinstance(transitions, (list, tuple)):
        transitions = payload_mapping(row).get('transitions')
    return normalize_transition_contract_rows(transitions)


def chronicle_transition_reuse_decisions(row: Dict[str, object]) -> List[str]:
    """Return normalized reuse decisions for one chronicle row."""
    transition_rows = chronicle_transition_contract_rows(row)
    if transition_rows:
        return transition_contract_value_tokens(transition_rows, key='reuse_decision')
    return normalize_task_kernel_metadata_tokens(
        chronicle_task_kernel_metadata_snapshot(row).get('transition_reuse_decisions') or []
    )


def chronicle_compaction_required(row: Dict[str, object]) -> bool:
    """Return whether one chronicle row marks compaction as required."""
    transition_rows = chronicle_transition_contract_rows(row)
    if transition_rows:
        return transition_contract_any_compaction_required(transition_rows)
    return bool(chronicle_task_kernel_metadata_snapshot(row).get('compaction_required'))


def chronicle_task_kernel_metadata_snapshot(row: Dict[str, object]) -> Dict[str, object]:
    """Return one normalized kernel metadata snapshot from a chronicle row.

    Chronicle normalization rules:
    - `reuse_decision` backfills `transition_reuse_decisions`;
    - missing `transition_ids` derive from `stage + subject_ids`;
    - `kernel_compaction_frontload` implies `compaction_required`.
    """
    payload = mapping_copy(row)
    transition_rows = chronicle_transition_contract_rows(payload)
    if transition_rows:
        payload['subject_ids'] = transition_contract_value_tokens(
            transition_rows, key='subject_ids'
        )
        payload['transition_ids'] = transition_contract_value_tokens(transition_rows, key='id')
        payload['transition_reuse_decisions'] = transition_contract_value_tokens(
            transition_rows,
            key='reuse_decision',
        )
        payload['compaction_required'] = transition_contract_any_compaction_required(
            transition_rows
        )
    raw_subject_ids = payload.get('subject_ids')
    subject_ids = normalize_task_kernel_metadata_tokens(raw_subject_ids)
    if subject_ids:
        payload['subject_ids'] = subject_ids
    transition_ids = payload.get('transition_ids')
    if not isinstance(transition_ids, (list, tuple, str)):
        stage = str(payload.get('stage') or '').strip()
        transition_id = (
            build_transition_contract_id(stage, subject_ids) if stage and subject_ids else ''
        )
        if transition_id:
            payload['transition_ids'] = [transition_id]
    if not isinstance(payload.get('transition_reuse_decisions'), (list, tuple, str)):
        payload['transition_reuse_decisions'] = payload.get('reuse_decision')
    if payload.get('kernel_compaction_frontload') and not payload.get('compaction_required'):
        payload['compaction_required'] = True
    return normalize_task_kernel_metadata_snapshot(payload)
