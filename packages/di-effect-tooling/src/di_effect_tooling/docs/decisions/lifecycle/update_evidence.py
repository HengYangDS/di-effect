"""Decision-update authority and evidence validation.

Responsibility: validate CLI-provided Decision Change Ledger authority and evidence values.
Usage: imported by ``di-effect docs decision update``.
Boundary: update-command input validation only; steady-state ledger parsing lives in quality checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Set

from di_effect_tooling.docs.decisions.ledger.quality import authority_delta_findings
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.quality import is_underspecific_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.references import LedgerEvidenceReference
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_reference_findings
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_references

# ============================================================================
# Types and Constants
# ============================================================================

_BROAD_BODY_ANCHORS = {'context', 'decision', 'summary', 'evidence'}

# ============================================================================
# Public API
# ============================================================================


def update_evidence_quality_findings(
    record_id: str,
    change_class: str,
    authority_delta: str,
    evidence: str,
    *,
    root: Path,
    record_path: Path,
    record_text: str,
) -> List[str]:
    """Return update-command findings for authority delta and evidence inputs."""
    findings: List[str] = []
    findings.extend(_cli_authority_delta_findings(record_id, change_class, authority_delta))
    if evidence and is_generic_ledger_evidence(evidence):
        findings.append(
            '{}: --evidence must reference concrete body, spec, proof, or review evidence'.format(
                record_id
            )
        )
    if evidence and is_underspecific_ledger_evidence(evidence):
        findings.append(
            '{}: --evidence must not point only at a broad record section'.format(record_id)
        )
    if evidence:
        findings.extend(
            ledger_evidence_reference_findings(
                root=root,
                record_path=record_path,
                record_text=record_text,
                evidence=evidence,
                label='{}: --evidence'.format(record_id),
            )
        )
        findings.extend(
            _cli_evidence_kind_findings(
                record_id,
                change_class,
                ledger_evidence_references(
                    root=root,
                    record_path=record_path,
                    record_text=record_text,
                    evidence=evidence,
                    label='{}: --evidence'.format(record_id),
                ),
            )
        )
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


def _cli_authority_delta_findings(
    record_id: str,
    change_class: str,
    authority_delta: str,
) -> List[str]:
    findings = authority_delta_findings(
        '{}: --authority-delta'.format(record_id),
        change_class,
        authority_delta,
    )
    return [
        finding.replace(
            '{}: --authority-delta authority delta'.format(record_id),
            '{}: --authority-delta'.format(record_id),
        )
        for finding in findings
    ]


def _cli_evidence_kind_findings(
    record_id: str,
    change_class: str,
    references: List[LedgerEvidenceReference],
) -> List[str]:
    kinds = {str(getattr(reference, 'kind', '') or '') for reference in references}
    if not kinds:
        return []
    if change_class == 'Accepted' and 'body-anchor' not in kinds:
        return [
            '{}: --evidence for Accepted must include a decision-record body anchor'.format(
                record_id
            )
        ]
    if change_class in {'Amended', 'Clarified'} and not kinds.intersection(
        {'body-anchor', 'repo-path-anchor', 'repo-path', 'openspec-spec-scenario'}
    ):
        return [
            '{}: --evidence for {} must include a body, repo, or spec reference'.format(
                record_id,
                change_class,
            )
        ]
    if change_class == 'Mechanized':
        return _mechanized_evidence_findings(record_id, references, kinds)
    if change_class == 'Superseded' and not kinds.intersection(
        {'body-anchor', 'repo-path-anchor', 'registry-artifact'}
    ):
        return [
            '{}: --evidence for Superseded must include supersession body or registry evidence'.format(
                record_id
            )
        ]
    return []


def _mechanized_evidence_findings(
    record_id: str,
    references: List[LedgerEvidenceReference],
    kinds: Set[str],
) -> List[str]:
    if kinds.difference({'body-anchor'}):
        return []
    anchors = {
        str(getattr(reference, 'anchor', '') or '').strip().lower() for reference in references
    }
    if anchors.difference(_BROAD_BODY_ANCHORS):
        return []
    return [
        '{}: --evidence for Mechanized must include code, spec, proof, registry, generated-artifact, or specific body evidence'.format(
            record_id
        )
    ]
