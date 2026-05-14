"""Typed decision-ledger impact semantics.

Responsibility: classify ledger impact text into reviewer-facing categories.
Usage: imported by ledger validation, decision changelog, coverage matrix, and update preflight.
Boundary: impact category policy only; versioning and row parsing live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

# ============================================================================
# Types and Constants
# ============================================================================

IMPACT_CATEGORIES = (
    'authority',
    'implementation',
    'specification',
    'registry',
    'process',
    'review',
    'supersession',
    'generated-artifact',
)
_CATEGORY_KEYWORDS = (
    ('supersession', ('supersed', 'transfer')),
    (
        'implementation',
        ('implementation', 'code', 'package', 'runtime', 'module', 'path', 'import'),
    ),
    ('specification', ('openspec', 'spec', 'scenario', 'requirement')),
    ('registry', ('registry', 'manifest', 'catalog', 'docos')),
    (
        'generated-artifact',
        ('generated', 'artifact', 'graph', 'changelog', 'index', 'map', 'proof', 'enforcement'),
    ),
    ('process', ('command', 'process', 'tool', 'workflow', 'worktree', 'policy', 'gate')),
    ('review', ('review', 'freshness', 'trace', 'evidence', 'audit')),
    ('authority', ('authority', 'ruling', 'decision', 'boundary', 'interpretation')),
)
_ALLOWED_CLASS_CATEGORIES = {
    'Accepted': {'authority', 'process', 'implementation', 'specification', 'registry'},
    'Amended': set(IMPACT_CATEGORIES) - {'supersession'},
    'Clarified': set(IMPACT_CATEGORIES) - {'supersession'},
    'Mechanized': {
        'implementation',
        'specification',
        'registry',
        'process',
        'review',
        'generated-artifact',
    },
    'Superseded': {'supersession', 'authority'},
}

# ============================================================================
# Public API
# ============================================================================


def impact_category(impact: str, change_class: str = '', authority_delta: str = '') -> str:
    """Return the canonical impact category for one ledger event."""
    primary = _category_from_text(impact, change_class)
    if primary:
        return primary
    secondary = _category_from_text(authority_delta, change_class)
    if secondary:
        return secondary
    if change_class == 'Superseded':
        return 'supersession'
    if change_class == 'Mechanized':
        return 'generated-artifact'
    return 'authority'


def impact_category_findings(
    label: str,
    impact: str,
    *,
    change_class: str,
    authority_delta: str = '',
) -> List[str]:
    """Return findings when impact text does not fit the change class."""
    category = impact_category(impact, change_class=change_class, authority_delta=authority_delta)
    allowed = _ALLOWED_CLASS_CATEGORIES.get(change_class)
    if allowed is None or category in allowed:
        return []
    return [
        '{}: {} impact category {} is not valid for this change class'.format(
            label,
            change_class,
            category,
        )
    ]


def impact_category_summary(
    impact: str,
    *,
    change_class: str,
    authority_delta: str = '',
) -> str:
    """Return a stable impact category label for reports."""
    return impact_category(impact, change_class=change_class, authority_delta=authority_delta)


# ============================================================================
# Private Helpers
# ============================================================================


def _category_from_text(text: str, change_class: str) -> str:
    value = str(text or '').lower()
    if not value:
        return ''
    for category, keywords in _CATEGORY_KEYWORDS:
        if category == 'supersession' and change_class != 'Superseded':
            continue
        if any(keyword in value for keyword in keywords):
            return category
    return ''
