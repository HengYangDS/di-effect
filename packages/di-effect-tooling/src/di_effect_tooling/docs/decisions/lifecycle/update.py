"""Decision-record update runtime.

Responsibility: update one ADR/DEC semantic metadata slice and refresh derived decision artifacts.
Usage: invoked by ``di-effect docs decision update``.
Boundary: metadata, frontmatter, and latest ledger row only; decision prose edits remain manual.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.ledger.evidence import evidence_type_summary
from di_effect_tooling.docs.decisions.ledger.guardrails import authoring_guardrail_findings
from di_effect_tooling.docs.decisions.ledger.impact import impact_category_findings
from di_effect_tooling.docs.decisions.ledger.impact import impact_category_summary
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_references
from di_effect_tooling.docs.decisions.ledger.semantics import CHANGE_CLASSES
from di_effect_tooling.docs.decisions.ledger.semantics import default_impact
from di_effect_tooling.docs.decisions.ledger.semantics import impact_quality_findings
from di_effect_tooling.docs.decisions.ledger.semantics import next_semantic_version
from di_effect_tooling.docs.decisions.ledger.semantics import normalize_bump
from di_effect_tooling.docs.decisions.ledger.semantics import semantic_version_findings
from di_effect_tooling.docs.decisions.lifecycle.transaction import TextUpdate
from di_effect_tooling.docs.decisions.lifecycle.transaction import apply_text_updates
from di_effect_tooling.docs.decisions.lifecycle.transaction import emit_dry_run_report
from di_effect_tooling.docs.decisions.lifecycle.update_evidence import (
    update_evidence_quality_findings,
)
from di_effect_tooling.docs.decisions.metadata.order import normalize_decision_metadata_block
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.decisions.records.codec import LedgerRow
from di_effect_tooling.docs.quality.decisions._decision_ledger import (
    decision_change_ledger_findings,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.artifacts import (
    plan_decision_artifact_updates,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Update one decision record and refresh generated decision artifacts."""
    report_title = str(getattr(args, 'report_title', '') or 'Decision update')
    root = repo_root()
    record_id = str(getattr(args, 'record_id', '') or '').strip().upper()
    findings: List[str] = []
    location = DECISION_RECORDS.locate_record(root, record_id)
    if location is None:
        return emit_findings(report_title, [f'unknown decision record: {record_id}'])
    text = read_text(location.path, encoding='utf-8')
    fields = DECISION_RECORDS.metadata_fields(text)
    from_version = _required_arg(args, 'from_version', '--from-version', record_id, findings)
    change_date = _required_arg(args, 'change_date', '--change-date', record_id, findings)
    review_date = _required_arg(args, 'review_date', '--review-date', record_id, findings)
    change_class = _required_arg(args, 'change_class', '--change-class', record_id, findings)
    authority_delta = _required_arg(
        args,
        'authority_delta',
        '--authority-delta',
        record_id,
        findings,
    )
    evidence = _required_arg(args, 'evidence', '--evidence', record_id, findings)
    bump = normalize_bump(getattr(args, 'bump', None))
    version = _decision_update_version(
        record_id,
        fields,
        raw_version=getattr(args, 'version', None),
        bump=bump,
        change_class=change_class,
        findings=findings,
    )
    impact = str(getattr(args, 'impact', '') or '').strip() or default_impact(
        change_class,
        authority_delta,
    )
    ledger_rows = DECISION_RECORDS.ledger_rows(text)
    findings.extend(
        _update_invariant_findings(
            record_id,
            fields,
            ledger_rows,
            from_version=from_version,
            version=version,
            change_date=change_date,
            review_date=review_date,
            change_class=change_class,
            bump=bump,
        )
    )
    findings.extend(
        update_evidence_quality_findings(
            record_id,
            change_class,
            authority_delta,
            evidence,
            root=root,
            record_path=location.path,
            record_text=text,
        )
    )
    findings.extend(authoring_guardrail_findings(f'{record_id}: --impact', impact))
    findings.extend(impact_quality_findings(f'{record_id}: --impact', impact))
    findings.extend(
        impact_category_findings(
            f'{record_id}: --impact',
            impact,
            change_class=change_class,
            authority_delta=authority_delta,
        )
    )
    if DECISION_RECORDS.ledger_insert_index(text) is None:
        findings.append(f'{record_id}: Decision Change Ledger table header is required')
    if findings:
        return emit_findings(report_title, findings)
    next_text = DECISION_RECORDS.replace_metadata_field(text, 'Decision Version', version)
    next_text = DECISION_RECORDS.replace_metadata_field(
        next_text,
        'Decision Change Date',
        change_date,
    )
    next_text = DECISION_RECORDS.replace_metadata_field(
        next_text,
        'Record Review Date',
        review_date,
    )
    next_text = normalize_decision_metadata_block(next_text, location.kind)
    next_text = DECISION_RECORDS.replace_frontmatter(next_text, location=location)
    next_text = DECISION_RECORDS.prepend_ledger_row(
        next_text,
        version=version,
        change_date=change_date,
        change_class=change_class,
        authority_delta=authority_delta,
        impact=impact,
        evidence=evidence,
    )
    generated_findings = decision_change_ledger_findings(
        DECISION_RECORDS.format_path(root, location.path),
        next_text,
        DECISION_RECORDS.metadata_fields(next_text),
        root=root,
        record_path=location.path,
    )
    if generated_findings:
        return emit_findings(
            report_title,
            [
                f'{record_id}: generated update would violate decision-ledger quality',
                *generated_findings,
            ],
        )
    text_updates = [
        TextUpdate(path=location.path, before=text, after=next_text),
    ]
    text_updates = [update for update in text_updates if update.after != update.before]
    artifact_updates = []
    if bool(getattr(args, 'refresh_derived', True)):
        artifact_updates, artifact_findings = plan_decision_artifact_updates(
            record_overrides={location.path.resolve(): next_text}
        )
        if artifact_findings:
            return emit_findings(
                report_title,
                [
                    f'{record_id}: generated artifact refresh would violate decision-artifact boundaries',
                    *artifact_findings,
                ],
            )
    planned_updates = [
        *text_updates,
        *[
            TextUpdate(path=update.path, before=update.before, after=update.after)
            for update in artifact_updates
            if update.after != update.before
        ],
    ]
    if bool(getattr(args, 'dry_run', False)):
        references = ledger_evidence_references(
            root=root,
            record_path=location.path,
            record_text=text,
            evidence=evidence,
            label=f'{record_id}: --evidence',
        )
        emit_dry_run_report(
            f'{report_title} dry-run',
            record_id=record_id,
            root=root,
            updates=planned_updates,
            from_version=from_version,
            version=version,
            preflight_bullets=_preflight_bullets(
                root,
                artifact_updates,
                bump=bump,
                evidence_types=evidence_type_summary(references),
                impact_category=impact_category_summary(
                    impact,
                    change_class=change_class,
                    authority_delta=authority_delta,
                ),
            ),
        )
        return emit_findings(
            report_title,
            [],
            success_detail=(
                f'{record_id} dry-run: {DECISION_RECORDS.format_path(root, location.path)} '
                f'{from_version} -> {version}; precheck: {len(planned_updates)} file(s) planned'
            ),
        )
    apply_text_updates(planned_updates)
    return emit_findings(
        report_title,
        [],
        success_detail=f'{record_id} updated at {DECISION_RECORDS.format_path(root, location.path)}; precheck: {len(artifact_updates)} derived artifact(s) planned',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _required_arg(
    args: object,
    attr: str,
    option: str,
    record_id: str,
    findings: List[str],
) -> str:
    value = str(getattr(args, attr, '') or '').strip()
    if not value:
        findings.append(f'{record_id}: {option} is required for every decision update')
    return value


def _decision_update_version(
    record_id: str,
    fields: Dict[str, str],
    *,
    raw_version: object,
    bump: str,
    change_class: str,
    findings: List[str],
) -> str:
    value = str(raw_version or '').strip()
    if value:
        return value
    current_version = fields.get('Decision Version', '')
    if not current_version or not DECISION_RECORDS.VERSION_RE.match(current_version):
        findings.append(
            f'{record_id}: --version is required when current Decision Version is missing or malformed'
        )
        return value
    if change_class == 'Accepted':
        findings.append(
            f'{record_id}: --version is required because Accepted cannot update an existing record'
        )
        return value
    if bump not in {'minor', 'major'}:
        findings.append(f'{record_id}: --bump must be minor or major')
        return value
    return next_semantic_version(current_version, bump=bump)


def _update_invariant_findings(
    record_id: str,
    fields: Dict[str, str],
    ledger_rows: List[LedgerRow],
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
        findings.append(
            f'{record_id}: --review-date {review_date} must not be earlier than --change-date {change_date}'
        )
    if change_class and change_class not in CHANGE_CLASSES:
        findings.append(f'{record_id}: --change-class {change_class} is not allowed')
    findings.extend(_source_version_findings(record_id, fields, from_version))
    findings.extend(
        _version_progress_findings(
            record_id,
            fields,
            ledger_rows,
            version,
            change_class=change_class,
            bump=bump,
        )
    )
    findings.extend(_change_date_progress_findings(record_id, fields, change_date))
    return findings


def _source_version_findings(
    record_id: str,
    fields: Dict[str, str],
    from_version: str,
) -> List[str]:
    if not from_version:
        return []
    findings: List[str] = []
    if not DECISION_RECORDS.VERSION_RE.match(from_version):
        findings.append(f'{record_id}: --from-version must use major.minor form')
        return findings
    current_version = fields.get('Decision Version', '')
    if not current_version:
        findings.append(f'{record_id}: current Decision Version is required before update')
        return findings
    if not DECISION_RECORDS.VERSION_RE.match(current_version):
        findings.append(
            f'{record_id}: current Decision Version {current_version} must use major.minor form'
        )
        return findings
    if from_version != current_version:
        findings.append(
            f'{record_id}: --from-version {from_version} must match current Decision Version {current_version}'
        )
    return findings


def _version_progress_findings(
    record_id: str,
    fields: Dict[str, str],
    ledger_rows: List[LedgerRow],
    version: str,
    *,
    change_class: str,
    bump: str,
) -> List[str]:
    if not DECISION_RECORDS.VERSION_RE.match(version or ''):
        return []
    findings: List[str] = []
    current_version = fields.get('Decision Version', '')
    if DECISION_RECORDS.VERSION_RE.match(current_version) and DECISION_RECORDS.parse_version(
        version
    ) <= DECISION_RECORDS.parse_version(current_version):
        findings.append(
            f'{record_id}: --version {version} must be greater than current Decision Version {current_version}'
        )
    ledger_versions = {row.version for row in ledger_rows}
    if version in ledger_versions:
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
    return findings


def _change_date_progress_findings(
    record_id: str,
    fields: Dict[str, str],
    change_date: str,
) -> List[str]:
    current_date = fields.get('Decision Change Date', '')
    if not (
        DECISION_RECORDS.DATE_RE.match(change_date or '')
        and DECISION_RECORDS.DATE_RE.match(current_date)
    ):
        return []
    if change_date >= current_date:
        return []
    return [
        f'{record_id}: --change-date {change_date} must not be earlier than current Decision Change Date {current_date}'
    ]


def _preflight_bullets(
    root: Path,
    artifact_updates: Sequence[object],
    *,
    bump: str,
    evidence_types: str = '-',
    impact_category: str = 'authority',
) -> List[str]:
    bullets = [
        f'confirm semantic version bump policy is {bump}',
        f'confirm impact category is {impact_category}',
        f'confirm typed evidence coverage is {evidence_types}',
        'review generated artifact plan before rerunning without --dry-run',
        'confirm implementation-link impact text covers every changed bound path',
        'confirm ledger evidence resolves to concrete body, spec, proof, registry, or generated artifact support',
    ]
    if artifact_updates:
        bullets.extend(
            'planned derived artifact: {}'.format(
                DECISION_RECORDS.format_path(root, getattr(update, 'path', root))
            )
            for update in artifact_updates
        )
    else:
        bullets.append('no derived artifact changes are planned')
    return bullets
