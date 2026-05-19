"""Skill-activation obligation aggregation helpers.

Responsibility: aggregate preflight, in-flight, and closure obligations from active skills.
Usage: import from activation, governance-facts, or universal-gate consumers.
Boundary: obligation projection only; policy loading and manifest I/O stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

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


def collect_activation_obligations(payload: Mapping[str, object]) -> dict[str, list[str]]:
    """Return ordered unique skill obligations from one activation payload."""
    obligations = _empty_activation_obligations()
    _extend_from_mapping(obligations, mapping_or_empty(payload.get('obligations')))
    _extend_from_mapping(obligations, mapping_or_empty(payload.get('activation_obligations')))
    _extend_from_skills(obligations, mapping_sequence(payload.get('skills')))
    return obligations


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_activation_obligations() -> dict[str, list[str]]:
    return {field: [] for field in ACTIVATION_OBLIGATION_FIELDS}


def _extend_from_mapping(
    obligations: dict[str, list[str]],
    raw_obligations: Mapping[str, object] | None,
) -> None:
    if raw_obligations is None:
        return
    for field in ACTIVATION_OBLIGATION_FIELDS:
        values = raw_obligations.get(field)
        _extend_field(obligations, field, values)


def _extend_from_skills(
    obligations: dict[str, list[str]], skills: Sequence[Mapping[str, object]]
) -> None:
    for raw_skill in skills:
        for field in ACTIVATION_OBLIGATION_FIELDS:
            _extend_field(obligations, field, raw_skill.get(field))


def _extend_field(obligations: dict[str, list[str]], field: str, raw_values: object) -> None:
    if not isinstance(raw_values, list):
        return
    current = obligations[field]
    seen = set(current)
    for value in text_tokens(raw_values):
        if not value or value in seen:
            continue
        current.append(value)
        seen.add(value)
