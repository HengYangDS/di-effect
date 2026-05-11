"""Skill-activation obligation aggregation helpers.

Responsibility: aggregate preflight, in-flight, and closure obligations from active skills.
Usage: import from activation, governance-facts, or universal-gate consumers.
Boundary: obligation projection only; policy loading and manifest I/O stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

ACTIVATION_OBLIGATION_FIELDS = (
    'pre_reads',
    'during_rules',
    'post_checks',
    'broadcast_targets',
    'closure_artifacts',
)

# ============================================================================
# Public API
# ============================================================================


def collect_activation_obligations(payload: Mapping[str, object]) -> Dict[str, List[str]]:
    """Return ordered unique skill obligations from one activation payload."""
    obligations = _empty_activation_obligations()
    _extend_from_mapping(obligations, mapping_or_empty(payload.get('obligations')))
    _extend_from_mapping(obligations, mapping_or_empty(payload.get('activation_obligations')))
    _extend_from_skills(obligations, mapping_sequence(payload.get('skills')))
    return obligations


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_activation_obligations() -> Dict[str, List[str]]:
    return {field: [] for field in ACTIVATION_OBLIGATION_FIELDS}


def _extend_from_mapping(
    obligations: Dict[str, List[str]],
    raw_obligations: Optional[Mapping[str, object]],
) -> None:
    if raw_obligations is None:
        return
    for field in ACTIVATION_OBLIGATION_FIELDS:
        values = raw_obligations.get(field)
        _extend_field(obligations, field, values)


def _extend_from_skills(
    obligations: Dict[str, List[str]], skills: Sequence[Mapping[str, object]]
) -> None:
    for raw_skill in skills:
        for field in ACTIVATION_OBLIGATION_FIELDS:
            _extend_field(obligations, field, raw_skill.get(field))


def _extend_field(obligations: Dict[str, List[str]], field: str, raw_values: object) -> None:
    if not isinstance(raw_values, list):
        return
    current = obligations[field]
    seen = set(current)
    for value in text_tokens(raw_values):
        if not value or value in seen:
            continue
        current.append(value)
        seen.add(value)
