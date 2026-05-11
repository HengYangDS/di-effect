"""Generic chronicle row helpers.

Responsibility: expose stable entry, timestamp, and token helpers for Chronicle rows.
Usage: use from scripts and tooling helpers that aggregate `kernel.chronicle` rows.
Boundary: generic row helpers only; transition-aware projections live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_tokens
from di_effect_contracts.repo.transitions.contract.build import build_transition_contract_id
from di_effect_contracts.repo.transitions.contract.queries import transition_contract_value_tokens

from .transition_projection import chronicle_task_kernel_metadata_snapshot
from .transition_projection import chronicle_transition_contract_rows

# ============================================================================
# Public API
# ============================================================================


def chronicle_is_event(row: Dict[str, object]) -> bool:
    """Return whether one row is a kernel chronicle event."""
    return _chronicle_row_type(row) == 'kernel.chronicle'


def chronicle_entry_kind(row: Dict[str, object]) -> str:
    """Return one chronicle entry kind token."""
    return str(row.get('entry_kind') or '').strip()


def chronicle_row_timestamp(row: Dict[str, object]) -> str:
    """Return the most specific timestamp available for one chronicle row."""
    for key in ('recorded_at_utc', 'generated_at_utc'):
        token = str(row.get(key) or '').strip()
        if token:
            return token
    return ''


def chronicle_string_tokens(value: object) -> List[str]:
    """Return non-empty string tokens from one list-like or scalar value."""
    if isinstance(value, str):
        token = value.strip()
        return [token] if token else []
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def chronicle_row_tokens(row: Dict[str, object], *, key: str) -> List[str]:
    """Return normalized token lists from one chronicle row."""
    transition_key = _transition_contract_token_field(key)
    if transition_key:
        transition_rows = chronicle_transition_contract_rows(row)
        if transition_rows:
            return transition_contract_value_tokens(transition_rows, key=transition_key)
    if key in TASK_KERNEL_METADATA_LIST_FIELDS:
        return normalize_task_kernel_metadata_tokens(
            chronicle_task_kernel_metadata_snapshot(row).get(key)
        )
    values = row.get(key)
    if key == 'transition_ids' and not isinstance(values, (list, tuple)):
        stage = str(row.get('stage') or '').strip()
        subject_ids = chronicle_row_tokens(row, key='subject_ids')
        transition_token = build_transition_contract_id(stage, subject_ids) if subject_ids else ''
        return [transition_token] if transition_token else []
    if key == 'transition_reuse_decisions' and not isinstance(values, (list, tuple, str)):
        values = row.get('reuse_decision')
    return chronicle_string_tokens(values)


# ============================================================================
# Private Helpers
# ============================================================================


def _chronicle_row_type(row: Dict[str, object]) -> str:
    """Return one chronicle row type token."""
    return str(row.get('type') or '').strip()


def _transition_contract_token_field(key: str) -> str:
    if key == 'transition_ids':
        return 'id'
    if key == 'transition_reuse_decisions':
        return 'reuse_decision'
    if key == 'transition_verbs':
        return 'verbs'
    if key in {
        'subject_ids',
        'contract_ids',
        'owner_surfaces',
        'principle_ids',
        'proof_set_ids',
        'projection_ids',
        'construction_set_ids',
        'inscription_refs',
    }:
        return key
    return ''
