"""Semantic validation for decision-record supersession.

Responsibility: validate supersede version, ledger, impact, and evidence inputs.
Usage: imported by the decision lifecycle authoring workflow before planning file writes.
Boundary: supersede semantic checks only; archive moves and text transactions stay in authoring.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.docs.decisions.records.codec as decision_record_model
from di_effect_tooling.docs.decisions.ledger.evidence import evidence_requirement_findings
from di_effect_tooling.docs.decisions.ledger.guardrails import authoring_guardrail_findings
from di_effect_tooling.docs.decisions.ledger.impact import impact_category_findings
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_authority_delta
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.quality import is_underspecific_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_reference_findings
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_references
from di_effect_tooling.docs.decisions.ledger.semantics import CHANGE_CLASSES
from di_effect_tooling.docs.decisions.ledger.semantics import default_impact
from di_effect_tooling.docs.decisions.ledger.semantics import impact_quality_findings
from di_effect_tooling.docs.decisions.ledger.semantics import next_semantic_version
from di_effect_tooling.docs.decisions.ledger.semantics import semantic_version_findings
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS

# ============================================================================
# Public API
# ============================================================================


class SupersedeSemanticRequest(NamedTuple):
    """Inputs needed to validate the superseded record's semantic transition."""

    old_id: str
    old_location: Optional[decision_record_model.DecisionRecordLocation]
    from_version: str
    change_date: str
    review_date: str
    authority_delta: str
    evidence: str
    bump: str


def supersede_semantic_plan(
    root: Path,
    args: object,
    request: SupersedeSemanticRequest,
    *,
    findings: List[str],
) -> Tuple[str, str]:
    """Return planned version and impact while appending semantic findings."""
    if request.old_location is None:
        return '', ''
    old_text = DECISION_RECORDS.read_record_text(request.old_location)
    old_fields = DECISION_RECORDS.metadata_fields(old_text)
    version = _decision_update_version(
        request.old_id,
        old_fields,
        raw_version=getattr(args, 'version', None),
        bump=request.bump,
        findings=findings,
    )
    impact = str(getattr(args, 'impact', '') or '').strip() or default_impact(
        'Superseded',
        request.authority_delta,
    )
    findings.extend(
        _semantic_update_findings(
            request.old_id,
            old_fields,
            DECISION_RECORDS.ledger_rows(old_text),
            from_version=request.from_version,
            version=version,
            change_date=request.change_date,
            review_date=request.review_date,
            change_class='Superseded',
            bump=request.bump,
        )
    )
    findings.extend(
        _evidence_quality_findings(
            request.old_id,
            request.authority_delta,
            request.evidence,
            root=root,
            record_path=request.old_location.path,
            record_text=old_text,
        )
    )
    _append_supersede_impact_findings(
        request.old_id,
        request.authority_delta,
        impact,
        findings,
    )
    return version, impact


# ============================================================================
# Private Helpers
# ============================================================================


def _append_supersede_impact_findings(
    old_id: str,
    authority_delta: str,
    impact: str,
    findings: List[str],
) -> None:
    findings.extend(impact_quality_findings(f'{old_id}: --impact', impact))
    findings.extend(authoring_guardrail_findings(f'{old_id}: --impact', impact))
    findings.extend(
        impact_category_findings(
            f'{old_id}: --impact',
            impact,
            change_class='Superseded',
            authority_delta=authority_delta,
        )
    )


def _decision_update_version(
    record_id: str,
    fields: dict,
    *,
    raw_version: object,
    bump: str,
    findings: List[str],
) -> str:
    value = str(raw_version or '').strip()
    if value:
        return value
    current_version = str(fields.get('Decision Version', '') or '')
    if not current_version or not DECISION_RECORDS.VERSION_RE.match(current_version):
        findings.append(
            f'{record_id}: --version is required when current Decision Version is missing or malformed'
        )
        return value
    if bump not in {'minor', 'major'}:
        findings.append(f'{record_id}: --bump must be minor or major')
        return value
    return next_semantic_version(current_version, bump=bump)


def _semantic_update_findings(  # noqa: C901
    record_id: str,
    fields: dict,
    ledger_rows: Sequence[decision_record_model.LedgerRow],
    *,
    from_version: str,
    version: str,
    change_date: str,
    review_date: str,
    change_class: str,
    bump: str,
) -> List[str]:
    findings: List[str] = []
    if version and not DECISION_RECORDS.VERSION_RE.match(version):
        findings.append(f'{record_id}: --version must use major.minor form')
    if from_version and not DECISION_RECORDS.VERSION_RE.match(from_version):
        findings.append(f'{record_id}: --from-version must use major.minor form')
    if change_date and not DECISION_RECORDS.DATE_RE.match(change_date):
        findings.append(f'{record_id}: --change-date must use YYYY-MM-DD')
    if review_date and not DECISION_RECORDS.DATE_RE.match(review_date):
        findings.append(f'{record_id}: --review-date must use YYYY-MM-DD')
    if (
        change_date
        and review_date
        and DECISION_RECORDS.DATE_RE.match(change_date)
        and DECISION_RECORDS.DATE_RE.match(review_date)
        and review_date < change_date
    ):
        findings.append(f'{record_id}: --review-date must not be earlier than --change-date')
    if change_class not in CHANGE_CLASSES:
        findings.append(f'{record_id}: --change-class {change_class} is not allowed')
    current_version = str(fields.get('Decision Version', '') or '')
    if from_version and current_version and from_version != current_version:
        findings.append(
            f'{record_id}: --from-version {from_version} must match current Decision Version {current_version}'
        )
    if (
        version
        and current_version
        and DECISION_RECORDS.VERSION_RE.match(version)
        and DECISION_RECORDS.VERSION_RE.match(current_version)
        and DECISION_RECORDS.parse_version(version)
        <= DECISION_RECORDS.parse_version(current_version)
    ):
        findings.append(
            f'{record_id}: --version {version} must be greater than current Decision Version {current_version}'
        )
    if version and version in {row.version for row in ledger_rows}:
        findings.append(
            f'{record_id}: --version {version} already exists in Decision Change Ledger'
        )
    findings.extend(
        semantic_version_findings(
            record_id,
            current_version=current_version,
            next_version=version,
            change_class=change_class,
            bump=bump,
        )
    )
    current_date = str(fields.get('Decision Change Date', '') or '')
    if (
        change_date
        and current_date
        and DECISION_RECORDS.DATE_RE.match(change_date)
        and DECISION_RECORDS.DATE_RE.match(current_date)
        and change_date < current_date
    ):
        findings.append(
            f'{record_id}: --change-date {change_date} must not be earlier than current Decision Change Date {current_date}'
        )
    return findings


def _evidence_quality_findings(
    record_id: str,
    authority_delta: str,
    evidence: str,
    *,
    root: Path,
    record_path: Path,
    record_text: str,
) -> List[str]:
    findings: List[str] = []
    findings.extend(
        authoring_guardrail_findings(f'{record_id}: --authority-delta', authority_delta)
    )
    if authority_delta and is_generic_authority_delta(authority_delta):
        findings.append(
            f'{record_id}: --authority-delta must describe the concrete authority change'
        )
    if evidence and is_generic_ledger_evidence(evidence):
        findings.append(
            f'{record_id}: --evidence must reference concrete body, spec, proof, or review evidence'
        )
    elif evidence and is_underspecific_ledger_evidence(evidence):
        findings.append(f'{record_id}: --evidence must not point only at a broad record section')
    elif evidence:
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
                'Superseded',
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
