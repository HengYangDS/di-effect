"""Skill proof strength predicates.

Responsibility: classify relation-proof ownership and acceptance quality.
Usage: shared by skill proof reports and skill opportunity scans.
Boundary: pure string predicates only; proof ledger loading stays in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

PROOF_COMPOSITION_CASE_KINDS = (
    'composition_activation',
    'conflict_resolution',
)
_PRIMARY_BOUNDARY_TOKENS = (
    'primary',
    'owner',
    'authority',
)
_SUPPORT_BOUNDARY_TOKENS = (
    'coactivate',
    'coactivation',
    'composition',
    'helper',
    'support',
    'supporting',
)
_CONFLICT_BOUNDARY_TOKENS = (
    'conflict',
    'exclude',
    'exclusion',
    'forbid',
    'forbidden',
    'instead',
    'resolve',
    'resolves',
)

# ============================================================================
# Public API
# ============================================================================


def proof_case_primary_suite_mismatch(
    *,
    skill_name: str,
    kind: str,
    expected_primary_skill: str,
) -> bool:
    """Return whether a relation proof case is owned by a non-primary proof suite."""
    return (
        kind in PROOF_COMPOSITION_CASE_KINDS
        and bool(expected_primary_skill)
        and expected_primary_skill != skill_name
    )


def proof_case_has_weak_relation_acceptance(
    *,
    kind: str,
    acceptance: Sequence[str],
) -> bool:
    """Return whether relation proof acceptance omits the routing boundary being proven."""
    if kind not in PROOF_COMPOSITION_CASE_KINDS or not acceptance:
        return False
    text = _acceptance_search_text(acceptance)
    if not _contains_any(text, _PRIMARY_BOUNDARY_TOKENS):
        return True
    if kind == 'composition_activation':
        return not _contains_any(text, _SUPPORT_BOUNDARY_TOKENS)
    return not _contains_any(text, _CONFLICT_BOUNDARY_TOKENS)


def proof_case_should_check_relation_acceptance(
    *,
    kind: str,
    expected_primary_skill: str,
    expected_supporting_skills: Sequence[str],
) -> bool:
    """Return whether relation-boundary acceptance is meaningful to inspect."""
    if kind == 'composition_activation':
        return bool(expected_primary_skill and expected_supporting_skills)
    if kind == 'conflict_resolution':
        return bool(expected_primary_skill)
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _acceptance_search_text(acceptance: Sequence[str]) -> str:
    return ' '.join(acceptance).replace('_', ' ').replace('-', ' ').lower()


def _contains_any(text: str, tokens: Sequence[str]) -> bool:
    return any(token in text for token in tokens)
