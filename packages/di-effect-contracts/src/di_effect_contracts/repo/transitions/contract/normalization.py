"""Governed transition contract normalization helpers.

Responsibility: normalize governed transition contract payloads into stable row structures.
Usage: import from contract builders, chronicle projections, and transition tests.
Boundary: normalization only; no planning heuristics, aggregation policy, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_contracts.repo.transitions.source.access import MISSING
from di_effect_contracts.repo.transitions.source.access import source_value
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens

from .fields import TRANSITION_CONTRACT_BOOL_FIELDS
from .fields import TRANSITION_CONTRACT_FIELDS
from .fields import TRANSITION_CONTRACT_LIST_FIELDS
from .fields import TRANSITION_CONTRACT_TEXT_FIELDS

# ============================================================================
# Types and Constants
# ============================================================================

_TRUE_TOKENS = {'1', 'true', 'yes', 'on'}

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_contract_snapshot(source: object) -> Dict[str, object]:
    """Return the full normalized governed transition contract with defaults."""
    payload = _transition_contract_defaults()
    payload.update(normalize_transition_contract_patch(source))
    return payload


def normalize_transition_contract_patch(source: object) -> Dict[str, object]:
    """Return normalized contract fields explicitly present on the source."""
    payload: Dict[str, object] = {}
    for field in TRANSITION_CONTRACT_FIELDS:
        raw = _source_value(source, field)
        if raw is MISSING or raw is None:
            continue
        payload[field] = _normalize_transition_contract_field(field, raw)
    return payload


def normalize_transition_contract_rows(rows: object) -> List[Dict[str, object]]:
    """Return compact normalized transition rows from one row collection."""
    if not isinstance(rows, (list, tuple)):
        return []
    from .build import build_transition_contract

    normalized: List[Dict[str, object]] = []
    for row in rows:
        patch = normalize_transition_contract_patch(row)
        if not patch:
            continue
        normalized.append(
            build_transition_contract(
                id=str(patch.get('id') or '').strip(),
                stage=str(patch.get('stage') or '').strip(),
                subject_ids=patch.get('subject_ids'),
                contract_ids=patch.get('contract_ids'),
                owner_surfaces=patch.get('owner_surfaces'),
                principle_ids=patch.get('principle_ids'),
                proof_set_ids=patch.get('proof_set_ids'),
                projection_ids=patch.get('projection_ids'),
                construction_set_ids=patch.get('construction_set_ids'),
                reuse_decision=str(patch.get('reuse_decision') or '').strip(),
                reuse_decision_source=str(patch.get('reuse_decision_source') or '').strip(),
                compaction_required=patch.get('compaction_required'),
                verbs=patch.get('verbs'),
                inscription_refs=patch.get('inscription_refs'),
            )
        )
    return normalized


def normalize_transition_contract_bool(value: object) -> bool:
    """Normalize bool-like contract values."""
    if isinstance(value, bool):
        return value
    return str(value or '').strip().lower() in _TRUE_TOKENS


def normalize_transition_contract_tokens(value: object) -> List[str]:
    """Normalize comma-separated/list contract values to stable ordered tokens."""
    if not isinstance(value, (str, list, tuple)):
        return []
    return collect_text_tokens(value, split_commas=True)


# ============================================================================
# Private Helpers
# ============================================================================


def _transition_contract_defaults() -> Dict[str, object]:
    payload: Dict[str, object] = dict.fromkeys(TRANSITION_CONTRACT_TEXT_FIELDS, '')
    payload.update(dict.fromkeys(TRANSITION_CONTRACT_BOOL_FIELDS, False))
    payload.update({field: [] for field in TRANSITION_CONTRACT_LIST_FIELDS})
    return payload


def _source_value(source: object, key: str) -> object:
    return source_value(source, key, nested_key='transition_contract')


def _normalize_transition_contract_field(field: str, value: object) -> object:
    if field in TRANSITION_CONTRACT_BOOL_FIELDS:
        return normalize_transition_contract_bool(value)
    if field in TRANSITION_CONTRACT_LIST_FIELDS:
        tokens = normalize_transition_contract_tokens(value)
        if field == 'verbs':
            return [token.lower() for token in tokens]
        return tokens
    token = str(value or '').strip()
    if field in ('stage', 'reuse_decision'):
        return token.lower()
    return token
