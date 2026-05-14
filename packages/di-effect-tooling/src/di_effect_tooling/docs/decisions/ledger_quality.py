"""Decision-record ledger quality predicates.

Responsibility: classify placeholder and generic ADR/DEC ledger values.
Usage: shared by decision-update authoring and decision-record quality gates.
Boundary: value classification only; record parsing and mutation stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import FrozenSet

# ============================================================================
# Types and Constants
# ============================================================================

_PLACEHOLDER_VALUES: FrozenSet[str] = frozenset(
    {
        '',
        '-',
        '...',
        'todo',
        'tbd',
        'n/a',
        'na',
        'none',
        'placeholder',
    }
)
_GENERIC_AUTHORITY_VALUES: FrozenSet[str] = frozenset(
    {
        'automated metadata update',
        'change ledger update',
        'doc update',
        'docs update',
        'documentation update',
        'maintenance update',
        'metadata update',
        'record maintenance',
        'record update',
        'update',
        'updated metadata',
        'updated record',
        'version bump',
    }
)
_GENERIC_EVIDENCE_VALUES: FrozenSet[str] = frozenset(
    {
        'automated metadata update',
        'decision body',
        'test',
        'tests',
        'unit test',
    }
)
_UNDERSPECIFIC_EVIDENCE_VALUES: FrozenSet[str] = frozenset(
    {
        '[context](#context)',
        '[decision](#decision)',
        '[evidence](#evidence)',
        '[summary](#summary)',
    }
)

# ============================================================================
# Public API
# ============================================================================


def is_generic_authority_delta(value: str) -> bool:
    """Return whether a ledger authority delta is only placeholder or maintenance text."""
    return _is_placeholder_value(value, _GENERIC_AUTHORITY_VALUES)


def is_generic_ledger_evidence(value: str) -> bool:
    """Return whether a ledger evidence value is only placeholder text."""
    return _is_placeholder_value(value, _GENERIC_EVIDENCE_VALUES)


def is_underspecific_ledger_evidence(value: str) -> bool:
    """Return whether evidence points only at a broad decision-record section."""
    return normalize_ledger_value(value) in _UNDERSPECIFIC_EVIDENCE_VALUES


def normalize_ledger_value(value: str) -> str:
    """Normalize a ledger value for placeholder-token comparison."""
    normalized = str(value or '').strip().lower()
    normalized = re.sub(r'[\s\t]+', ' ', normalized)
    return normalized.strip(' .,:;')


# ============================================================================
# Private Helpers
# ============================================================================


def _is_placeholder_value(value: str, generic_values: FrozenSet[str]) -> bool:
    normalized = normalize_ledger_value(value)
    return normalized in _PLACEHOLDER_VALUES or normalized in generic_values
