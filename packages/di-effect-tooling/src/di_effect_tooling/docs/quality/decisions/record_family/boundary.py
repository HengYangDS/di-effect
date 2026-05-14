"""ADR/DEC authority-boundary validation.

Responsibility: catch decision records assigned to the wrong ADR/DEC authority family.
Usage: invoked by ``di-effect docs check quality decision-boundary`` and decision authoring checks.
Boundary: conservative family classification only; detailed metadata and graph checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    decision_record_metadata_specs,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_authority_terms
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    decision_forbidden_fields,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_OVERLAP_TERM_THRESHOLD = 2

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run ADR/DEC authority-boundary validation."""
    del args
    root = repo_root()
    findings: List[str] = []
    for spec in decision_record_metadata_specs(root):
        findings.extend(_family_boundary_findings(root, spec))
    return emit_findings(
        'Decision boundary',
        findings,
        success_detail='ADR/DEC authority boundaries are classified',
        hint='Use ADR for architecture authority and DEC for tooling/process authority.',
    )


def decision_boundary_findings(root: Path) -> List[str]:
    """Return authority-boundary findings for all decision families."""
    findings: List[str] = []
    for spec in decision_record_metadata_specs(root):
        findings.extend(_family_boundary_findings(root, spec))
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


def _family_boundary_findings(root: Path, spec: DecisionRecordMetadataSpec) -> List[str]:
    findings: List[str] = []
    for path in DECISION_RECORDS.all_record_paths(root, spec):
        findings.extend(_record_boundary_findings(root, spec, path))
    return findings


def _record_boundary_findings(
    root: Path, spec: DecisionRecordMetadataSpec, path: Path
) -> List[str]:
    rel = DECISION_RECORDS.format_path(root, path)
    text = read_text(path, encoding='utf-8')
    fields = DECISION_RECORDS.metadata_fields(text)
    findings: List[str] = []
    scope = fields.get('Scope', '')
    title = _title_text(text)
    decision_text = _decision_section_text(text)
    evidence_text = f'{title} {scope} {decision_text}'.lower()
    own_terms = decision_authority_terms(spec.prefix, root)
    architecture_terms = decision_authority_terms('ADR', root)
    process_terms = decision_authority_terms('DEC', root)
    if spec.prefix == 'ADR':
        if scope and not _contains_any(evidence_text, own_terms):
            findings.append(
                f'{rel}: ADR scope must identify architecture, runtime, package, or kernel authority'
            )
        if _authority_overlap(evidence_text, other_terms=process_terms, own_terms=own_terms):
            findings.append(
                f'{rel}: ADR text looks process/tooling-owned; use DEC unless architecture authority is explicit'
            )
        return findings
    for field in decision_forbidden_fields(spec.prefix, root):
        if field in fields:
            if spec.prefix == 'DEC':
                findings.append(f'{rel}: DEC records must not declare ADR-only field {field}')
            else:
                findings.append(
                    f'{rel}: {spec.prefix} records must not declare forbidden field {field}'
                )
    if (
        scope
        and _contains_any(evidence_text, architecture_terms)
        and not _contains_any(evidence_text, own_terms)
    ):
        findings.append(
            f'{rel}: {spec.prefix} scope looks architecture-owned; use ADR unless tooling/process authority is explicit'
        )
    if _authority_overlap(evidence_text, other_terms=architecture_terms, own_terms=own_terms):
        findings.append(
            f'{rel}: DEC text looks architecture-owned; use ADR unless tooling/process authority is explicit'
        )
    return findings


def _contains_any(value: str, terms: Sequence[str]) -> bool:
    return any(term in value for term in terms)


def _authority_overlap(
    value: str,
    *,
    other_terms: Sequence[str],
    own_terms: Sequence[str],
) -> bool:
    other_hits = {term for term in other_terms if term in value}
    own_hits = {term for term in own_terms if term in value}
    return len(other_hits) >= _OVERLAP_TERM_THRESHOLD and not own_hits


def _title_text(text: str) -> str:
    for line in text.splitlines():
        if line.startswith('# '):
            return line[2:].strip()
    return ''


def _decision_section_text(text: str) -> str:
    marker = '## Decision'
    if marker not in text:
        return ''
    section = text.split(marker, 1)[1]
    if '\n## ' in section:
        section = section.split('\n## ', 1)[0]
    return section.strip()
