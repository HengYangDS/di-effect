"""Skill candidate name extraction from retained evidence text.

Responsibility: extract explicit skill candidate names from bounded text evidence.
Usage: called by skill opportunity evidence mining after text projection.
Boundary: name token parsing and namespace normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

import re

from di_effect_tooling.repo.opportunity.evidence.meta_skill import (
    evidence_explicit_meta_skill_names,
)

# ============================================================================
# Types and Constants
# ============================================================================

_SKILL_INVOCATION_TOKEN_RE = re.compile(r'\$[a-z0-9][a-z0-9-]*')
_SKILL_INVOCATION_NAMESPACES = ('di-effect-', 'openspec-')
_SKILL_GAP_MARKER_RE = re.compile(
    r'\b(?:missing|needed|candidate|new)\s+skill(?:\s+opportunity)?\s*[:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_SKILL_SUBJECT_FIRST_GAP_MARKER_RE = re.compile(
    r'\bskill\s+(?:gap|needed|missing|candidate|opportunity)\s*[:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_CJK_SKILL_GAP_MARKER_RE = re.compile(
    r'(?:缺少|需要|候选|新增|新的?)\s*(?:skill|技能)(?:机会|缺口)?\s*[\uFF1A:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)
_CJK_SKILL_SUBJECT_FIRST_GAP_MARKER_RE = re.compile(
    r'(?:skill|技能)\s*(?:机会|缺口|需要|缺少|候选)\s*[\uFF1A:=]\s*'
    r'([a-z0-9][a-z0-9-]*)',
    re.IGNORECASE,
)

# ============================================================================
# Public API
# ============================================================================


def evidence_skill_names(text: str, known_skill_names: frozenset[str]) -> tuple[str, ...]:
    """Return normalized explicit skill names mentioned by bounded text evidence."""
    names = _namespaced_skill_invocation_names(text)
    names.update(match.group(1).lower() for match in _SKILL_GAP_MARKER_RE.finditer(text))
    names.update(
        match.group(1).lower() for match in _SKILL_SUBJECT_FIRST_GAP_MARKER_RE.finditer(text)
    )
    names.update(match.group(1).lower() for match in _CJK_SKILL_GAP_MARKER_RE.finditer(text))
    names.update(
        match.group(1).lower() for match in _CJK_SKILL_SUBJECT_FIRST_GAP_MARKER_RE.finditer(text)
    )
    names.difference_update(evidence_explicit_meta_skill_names(text))
    normalized_names = {
        name
        for name in names
        if name.startswith(_SKILL_INVOCATION_NAMESPACES) or f'di-effect-{name}' not in names
    }
    return tuple(
        sorted(_normalize_evidence_skill_name(name, known_skill_names) for name in normalized_names)
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _namespaced_skill_invocation_names(text: str) -> set[str]:
    names = set()
    for token in _SKILL_INVOCATION_TOKEN_RE.findall(text):
        name = token[1:]
        if name.startswith(_SKILL_INVOCATION_NAMESPACES):
            names.add(name)
    return names


def _normalize_evidence_skill_name(name: str, known_skill_names: frozenset[str]) -> str:
    if name in known_skill_names or name.startswith(_SKILL_INVOCATION_NAMESPACES):
        return name
    for namespace in _SKILL_INVOCATION_NAMESPACES:
        namespaced_name = f'{namespace}{name}'
        if namespaced_name in known_skill_names:
            return namespaced_name
    default_namespace = _default_candidate_namespace(known_skill_names)
    if default_namespace:
        return f'{default_namespace}{name}'
    return name


def _default_candidate_namespace(known_skill_names: frozenset[str]) -> str:
    if any(not name.startswith(_SKILL_INVOCATION_NAMESPACES) for name in known_skill_names):
        return ''
    if any(name.startswith('di-effect-') for name in known_skill_names):
        return 'di-effect-'
    return ''
