"""Governance-kernel normalization helpers.

Responsibility: normalize shared governance-kernel tokens, reuse decisions, and source metadata.
Usage: import from sibling governance-kernel contract modules that need identical token semantics.
Boundary: normalization and lightweight value access only; no contract construction or effect logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Tuple

from di_effect_contracts.repo.transitions.contract.fields import TRANSITION_REUSE_DECISIONS
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_tokens,
)
from di_effect_contracts.repo.transitions.source.access import MISSING
from di_effect_contracts.repo.transitions.source.access import source_value

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_INTENT_STAGE = 'plan'
GOVERNANCE_INTENT_NESTED_KEY = 'governance_intent'
GOVERNANCE_SUBJECT_NESTED_KEY = 'governance_subject'

# ============================================================================
# Public API
# ============================================================================


def normalize_token_tuple(value: object) -> Tuple[str, ...]:
    """Return a de-duplicated tuple of normalized governance tokens."""
    return tuple(normalize_transition_contract_tokens(value))


def normalize_lower_token_tuple(value: object) -> Tuple[str, ...]:
    """Return normalized governance tokens folded to lowercase."""
    return tuple(item.lower() for item in normalize_token_tuple(value))


def normalize_reuse_decision(value: object) -> str:
    """Return one normalized governed-transition reuse decision."""
    reuse_decision = str(value or '').strip().lower()
    if reuse_decision and reuse_decision not in TRANSITION_REUSE_DECISIONS:
        message = f'unsupported reuse_decision: {reuse_decision}'
        raise ValueError(message)
    return reuse_decision


def build_governance_intent_id(stage: str, subject_ids: Tuple[str, ...]) -> str:
    """Build a stable governance intent id from stage and subject ids."""
    suffix = '__'.join(subject_ids) if subject_ids else 'unresolved'
    return f'governance.intent.{stage or DEFAULT_INTENT_STAGE}.{suffix}'


def first_source_value(source: object, *keys: str) -> object:
    """Return the first governance-scoped source value matching any key."""
    for key in keys:
        value = source_value(source, key, nested_key=GOVERNANCE_SUBJECT_NESTED_KEY)
        if value is not MISSING:
            return value
        value = source_value(source, key, nested_key=GOVERNANCE_INTENT_NESTED_KEY)
        if value is not MISSING:
            return value
    return None


def metadata_mapping(source: object) -> Dict[str, object]:
    """Return normalized metadata from a governance source row."""
    value = first_source_value(source, 'metadata')
    if isinstance(value, Mapping):
        return {str(key): item for key, item in value.items()}
    return {}


def merge_token_rows(rows: Iterable[object]) -> Tuple[str, ...]:
    """Return one ordered token set merged from multiple token rows."""
    tokens = []
    for row in rows:
        tokens.extend(normalize_token_tuple(row))
    return merge_token_values(tokens)


def merge_token_values(*values: object) -> Tuple[str, ...]:
    """Return one ordered token set merged from multiple token values."""
    rows = []
    seen = set()
    for value in values:
        for token in normalize_token_tuple(value):
            if token in seen:
                continue
            seen.add(token)
            rows.append(token)
    return tuple(rows)
