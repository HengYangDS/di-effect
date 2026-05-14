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

from di_effect_tooling.docs.decisions.ledger.evidence import evidence_requirement_findings
from di_effect_tooling.docs.decisions.ledger.guardrails import authoring_guardrail_findings
from di_effect_tooling.docs.decisions.ledger.quality import authority_delta_findings
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.quality import is_underspecific_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_reference_findings
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_references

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
    findings.extend(
        authoring_guardrail_findings(f'{record_id}: --authority-delta', authority_delta)
    )
    findings.extend(_cli_authority_delta_findings(record_id, change_class, authority_delta))
    if evidence and is_generic_ledger_evidence(evidence):
        findings.append(
            f'{record_id}: --evidence must reference concrete body, spec, proof, or review evidence'
        )
    if evidence and is_underspecific_ledger_evidence(evidence):
        findings.append(f'{record_id}: --evidence must not point only at a broad record section')
    if evidence:
        findings.extend(authoring_guardrail_findings(f'{record_id}: --evidence', evidence))
        findings.extend(
            ledger_evidence_reference_findings(
                root=root,
                record_path=record_path,
                record_text=record_text,
                evidence=evidence,
                label=f'{record_id}: --evidence',
            )
        )
        findings.extend(
            evidence_requirement_findings(
                record_id,
                change_class,
                ledger_evidence_references(
                    root=root,
                    record_path=record_path,
                    record_text=record_text,
                    evidence=evidence,
                    label=f'{record_id}: --evidence',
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
        f'{record_id}: --authority-delta',
        change_class,
        authority_delta,
    )
    return [
        finding.replace(
            f'{record_id}: --authority-delta authority delta',
            f'{record_id}: --authority-delta',
        )
        for finding in findings
    ]
