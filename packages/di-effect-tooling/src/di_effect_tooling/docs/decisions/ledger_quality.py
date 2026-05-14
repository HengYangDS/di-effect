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
from typing import List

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
_AMENDED_TOKENS: FrozenSet[str] = frozenset(
    {
        'add',
        'align',
        'allow',
        'centralize',
        'define',
        'document',
        'feature',
        'guard',
        'inline',
        'introduce',
        'make',
        'move',
        'normalize',
        'note',
        'plugin',
        'proposal',
        'promote',
        'proposed',
        'record',
        'reframe',
        'reinforce',
        'rejected',
        'remove',
        'rename',
        'replace',
        'require',
        'restore',
        'shorten',
        'split',
        'switch',
        'tighten',
        'update',
        'use',
    }
)
_CLARIFIED_TOKENS: FrozenSet[str] = frozenset(
    {
        'align',
        'clarify',
        'confirm',
        'document',
        'refresh',
        'record',
        'restore',
    }
)
_MECHANIZED_TOKENS: FrozenSet[str] = frozenset(
    {
        'add',
        'derive',
        'enforce',
        'enforcement',
        'generate',
        'guard',
        'mechanize',
        'mechanized',
        'validate',
    }
)
_SUPERSEDED_TOKENS: FrozenSet[str] = frozenset(
    {
        'archive',
        'mark',
        'move',
        'normalize',
        'replace',
        'restore',
        'supersede',
        'superseded',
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


def authority_delta_findings(label: str, change_class: str, value: str) -> List[str]:
    """Return class-aware findings for a ledger authority-delta cell."""
    findings: List[str] = []
    if not str(value or '').strip():
        return ['{} authority delta must be non-empty'.format(label)]
    if is_generic_authority_delta(value):
        return [
            '{} authority delta must describe the concrete authority change'.format(label),
        ]
    normalized = normalize_ledger_value(value)
    if change_class == 'Accepted':
        if normalized in {'initial', 'accepted'}:
            findings.append('{} Accepted delta must name the initial ruling'.format(label))
    elif change_class == 'Amended':
        findings.extend(
            _token_findings(
                label,
                normalized,
                allowed=_AMENDED_TOKENS,
                message='Amended delta must name the changed ruling or boundary',
            )
        )
    elif change_class == 'Clarified':
        findings.extend(
            _token_findings(
                label,
                normalized,
                allowed=_CLARIFIED_TOKENS,
                message='Clarified delta must name the precision added to the existing ruling',
            )
        )
    elif change_class == 'Mechanized':
        findings.extend(
            _token_findings(
                label,
                normalized,
                allowed=_MECHANIZED_TOKENS,
                message='Mechanized delta must name the enforcement, proof, or generated surface',
            )
        )
    elif change_class == 'Superseded':
        findings.extend(
            _token_findings(
                label,
                normalized,
                allowed=_SUPERSEDED_TOKENS,
                message='Superseded delta must name the authority transfer',
            )
        )
    return findings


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


def _token_findings(
    label: str,
    normalized: str,
    *,
    allowed: FrozenSet[str],
    message: str,
) -> List[str]:
    tokens = set(re.findall(r'[a-z]+', normalized))
    if tokens.intersection(allowed):
        return []
    return ['{} {}'.format(label, message)]
