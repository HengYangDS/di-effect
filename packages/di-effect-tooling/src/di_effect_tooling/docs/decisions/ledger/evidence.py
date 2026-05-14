"""Typed decision-ledger evidence semantics.

Responsibility: classify ledger evidence references and enforce change-class evidence requirements.
Usage: imported by ADR/DEC ledger checks, update commands, and generated decision artifacts.
Boundary: evidence type policy only; Markdown reference resolution stays in ``references``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence
from typing import Set

# ============================================================================
# Types and Constants
# ============================================================================

EVIDENCE_TYPES = (
    'body',
    'repository',
    'specification',
    'proof',
    'registry',
    'generated-artifact',
)
BROAD_BODY_ANCHORS = frozenset({'context', 'decision', 'summary', 'evidence'})
_REFERENCE_KIND_TYPES = {
    'body-anchor': 'body',
    'repo-path': 'repository',
    'repo-path-anchor': 'repository',
    'openspec-change': 'specification',
    'openspec-spec-scenario': 'specification',
    'test-proof': 'proof',
    'registry-artifact': 'registry',
}

# ============================================================================
# Public API
# ============================================================================


def evidence_type_for_reference(reference: object) -> str:
    """Return the canonical evidence type for one resolved ledger reference."""
    kind = str(getattr(reference, 'kind', '') or '')
    evidence_type = _REFERENCE_KIND_TYPES.get(kind, '')
    if evidence_type == 'registry' and _is_generated_artifact(reference):
        return 'generated-artifact'
    return evidence_type


def evidence_types_for_references(references: Sequence[object]) -> List[str]:
    """Return ordered unique evidence types from resolved ledger references."""
    types = {evidence_type_for_reference(reference) for reference in references}
    return [evidence_type for evidence_type in EVIDENCE_TYPES if evidence_type in types]


def evidence_requirement_findings(
    label: str,
    change_class: str,
    references: Sequence[object],
) -> List[str]:
    """Return change-class evidence requirement findings."""
    evidence_types = set(evidence_types_for_references(references))
    if not evidence_types:
        return []
    if change_class == 'Accepted':
        return _accepted_findings(label, evidence_types)
    if change_class in {'Amended', 'Clarified'}:
        return _semantic_change_findings(label, change_class, evidence_types)
    if change_class == 'Mechanized':
        return _mechanized_findings(label, references, evidence_types)
    if change_class == 'Superseded':
        return _superseded_findings(label, evidence_types)
    return []


def evidence_type_summary(references: Sequence[object]) -> str:
    """Return a stable comma-separated evidence type summary."""
    types = evidence_types_for_references(references)
    return ', '.join(types) if types else '-'


# ============================================================================
# Private Helpers
# ============================================================================


def _accepted_findings(label: str, evidence_types: Set[str]) -> List[str]:
    if 'body' in evidence_types:
        return []
    return [f'{label}: Accepted ledger evidence must include decision-record body evidence']


def _semantic_change_findings(
    label: str,
    change_class: str,
    evidence_types: Set[str],
) -> List[str]:
    if evidence_types.intersection({'body', 'repository', 'specification'}):
        return []
    return [
        f'{label}: {change_class} ledger evidence must include body, repository, or specification evidence'
    ]


def _mechanized_findings(
    label: str,
    references: Sequence[object],
    evidence_types: Set[str],
) -> List[str]:
    if evidence_types.difference({'body'}):
        return []
    anchors = {
        str(getattr(reference, 'anchor', '') or '').strip().lower() for reference in references
    }
    if anchors.difference(BROAD_BODY_ANCHORS):
        return []
    return [
        f'{label}: Mechanized ledger evidence must include code, spec, proof, registry, generated-artifact, or specific body evidence'
    ]


def _superseded_findings(label: str, evidence_types: Set[str]) -> List[str]:
    if evidence_types.intersection({'body', 'repository', 'registry', 'generated-artifact'}):
        return []
    return [
        f'{label}: Superseded ledger evidence must include supersession body, repository, registry, or generated-artifact evidence'
    ]


def _is_generated_artifact(reference: object) -> bool:
    path = getattr(reference, 'path', None)
    if isinstance(path, Path):
        return 'docs/_generated/' in path.as_posix()
    return 'docs/_generated/' in str(path or '')
