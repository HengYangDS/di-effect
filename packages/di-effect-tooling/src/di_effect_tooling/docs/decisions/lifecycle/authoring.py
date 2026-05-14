"""ADR/DEC decision-record authoring workflows.

Responsibility: create, supersede, archive, and check primary ADR/DEC records through one surface.
Usage: invoked by ``di-effect docs decision supersede|archive|check``.
Boundary: workflow orchestration over public decision-record primitives; CLI binding lives in command.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

import di_effect_tooling.docs.decisions.records.codec as decision_record_model
import di_effect_tooling.docs.quality.decisions.adr_metadata as adr_metadata_runtime
import di_effect_tooling.docs.quality.decisions.dec_metadata as dec_metadata_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as decision_artifacts_runtime
import di_effect_tooling.docs.quality.decisions.decision_integrity as decision_integrity_runtime
import di_effect_tooling.docs.quality.decisions.record_family.boundary as decision_boundary_runtime
import di_effect_tooling.docs.quality.decisions.record_family.symmetry as decision_family_symmetry_runtime
import di_effect_tooling.docs.quality.version_history as version_history_runtime
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_authority_delta
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.quality import is_underspecific_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_reference_findings
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions._decision_ledger import (
    decision_change_ledger_findings,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.artifacts import (
    sync_decision_artifacts,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHANGE_CLASSES = frozenset({'Accepted', 'Amended', 'Clarified', 'Mechanized', 'Superseded'})

# ============================================================================
# Public API
# ============================================================================


def run_supersede(args: object) -> int:
    """Supersede one accepted decision record with another accepted record."""
    root = repo_root()
    old_id = DECISION_RECORDS.normalize_record_id(str(getattr(args, 'record_id', '') or ''))
    new_id = DECISION_RECORDS.normalize_record_id(str(getattr(args, 'superseded_by', '') or ''))
    findings: List[str] = []
    old_location = DECISION_RECORDS.locate_record(root, old_id)
    new_location = DECISION_RECORDS.locate_record(root, new_id)
    if old_location is None:
        findings.append('supersede: unknown old decision record: {}'.format(old_id))
    if new_location is None:
        findings.append('supersede: unknown replacement decision record: {}'.format(new_id))
    from_version = _required_arg(args, 'from_version', '--from-version', old_id, findings)
    version = _required_arg(args, 'version', '--version', old_id, findings)
    change_date = _required_arg(args, 'change_date', '--change-date', old_id, findings)
    review_date = _required_arg(args, 'review_date', '--review-date', old_id, findings)
    authority_delta = _required_arg(args, 'authority_delta', '--authority-delta', old_id, findings)
    evidence = _required_arg(args, 'evidence', '--evidence', old_id, findings)
    if old_location is not None and new_location is not None:
        findings.extend(_supersede_shape_findings(old_id, old_location, new_id, new_location))
    if old_location is not None:
        old_text = DECISION_RECORDS.read_record_text(old_location)
        old_fields = DECISION_RECORDS.metadata_fields(old_text)
        findings.extend(
            _semantic_update_findings(
                old_id,
                old_fields,
                DECISION_RECORDS.ledger_rows(old_text),
                from_version=from_version,
                version=version,
                change_date=change_date,
                review_date=review_date,
                change_class='Superseded',
            )
        )
        findings.extend(
            _evidence_quality_findings(
                old_id,
                authority_delta,
                evidence,
                root=root,
                record_path=old_location.path,
                record_text=old_text,
            )
        )
    if findings:
        return emit_findings('Decision supersede', findings)
    old_location = _validated_record_location(old_location, 'old supersede decision')
    new_location = _validated_record_location(new_location, 'new supersede decision')
    old_text = DECISION_RECORDS.read_record_text(old_location)
    new_text = DECISION_RECORDS.read_record_text(new_location)
    next_old = _render_superseded_old_record(
        old_text,
        old_location=old_location,
        new_id=new_id,
        version=version,
        change_date=change_date,
        review_date=review_date,
        authority_delta=authority_delta,
        evidence=evidence,
    )
    next_new = _render_superseding_new_record(new_text, new_location=new_location, old_id=old_id)
    generated_findings = decision_change_ledger_findings(
        DECISION_RECORDS.format_path(root, old_location.path),
        next_old,
        DECISION_RECORDS.metadata_fields(next_old),
        root=root,
        record_path=old_location.path,
    )
    if generated_findings:
        return emit_findings(
            'Decision supersede',
            [
                '{}: generated supersession would violate decision-ledger quality'.format(old_id),
                *generated_findings,
            ],
        )
    archive_path = root / old_location.spec.archive_root / old_location.path.name
    if bool(getattr(args, 'dry_run', False)):
        return emit_findings(
            'Decision supersede',
            [],
            success_detail='{} dry-run: {} -> {}'.format(
                old_id,
                DECISION_RECORDS.format_path(root, old_location.path),
                DECISION_RECORDS.format_path(root, archive_path),
            ),
        )
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(archive_path, next_old, encoding='utf-8', newline='\n')
    if archive_path.resolve() != old_location.path.resolve():
        old_location.path.unlink()
    write_text(new_location.path, next_new, encoding='utf-8', newline='\n')
    if bool(getattr(args, 'refresh_derived', True)):
        sync_decision_artifacts()
    return emit_findings(
        'Decision supersede',
        [],
        success_detail='{} superseded by {}'.format(old_id, new_id),
    )


def run_archive(args: object) -> int:
    """Move an already superseded primary decision record into its archive directory."""
    root = repo_root()
    record_id = DECISION_RECORDS.normalize_record_id(str(getattr(args, 'record_id', '') or ''))
    location = DECISION_RECORDS.locate_record(root, record_id)
    if location is None:
        return emit_findings(
            'Decision archive', ['archive: unknown decision record: {}'.format(record_id)]
        )
    text = DECISION_RECORDS.read_record_text(location)
    fields = DECISION_RECORDS.metadata_fields(text)
    findings: List[str] = []
    if location.folder == 'archive':
        return emit_findings(
            'Decision archive',
            [],
            success_detail='{} already archived at {}'.format(
                record_id,
                DECISION_RECORDS.format_path(root, location.path),
            ),
        )
    if _normalize_status(fields.get('Status', '')) != 'Superseded':
        findings.append(
            '{}: use `di-effect docs decision supersede` before archive'.format(record_id)
        )
    if not fields.get('Superseded By', '').strip():
        findings.append(
            '{}: archived decision records must declare Superseded By'.format(record_id)
        )
    if findings:
        return emit_findings('Decision archive', findings)
    archive_path = root / location.spec.archive_root / location.path.name
    if bool(getattr(args, 'dry_run', False)):
        return emit_findings(
            'Decision archive',
            [],
            success_detail='{} dry-run: {} -> {}'.format(
                record_id,
                DECISION_RECORDS.format_path(root, location.path),
                DECISION_RECORDS.format_path(root, archive_path),
            ),
        )
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(archive_path, text, encoding='utf-8', newline='\n')
    location.path.unlink()
    if bool(getattr(args, 'refresh_derived', True)):
        sync_decision_artifacts()
    return emit_findings(
        'Decision archive',
        [],
        success_detail='{} archived at {}'.format(
            record_id, DECISION_RECORDS.format_path(root, archive_path)
        ),
    )


def run_check(args: object) -> int:
    """Run the complete ADR/DEC decision-record check set."""
    del args
    check_args = RuntimeNamespace(paths=[], targets_file=None)
    artifact_args = RuntimeNamespace(update_derived=False)
    version_args = RuntimeNamespace(
        paths=[
            Path('docs/adr'),
            Path('docs/dec'),
            Path('docs/guides/reference/decision-record-operating-model.md'),
        ],
        targets_file=None,
    )
    exit_codes = [
        adr_metadata_runtime.run(check_args),
        dec_metadata_runtime.run(check_args),
        decision_integrity_runtime.run(RuntimeNamespace()),
        decision_artifacts_runtime.run(artifact_args),
        decision_family_symmetry_runtime.run(RuntimeNamespace()),
        decision_boundary_runtime.run(RuntimeNamespace()),
        version_history_runtime.run(version_args),
    ]
    return 1 if any(exit_code for exit_code in exit_codes) else 0


# ============================================================================
# Private Helpers
# ============================================================================


def _required_arg(
    args: object,
    attr: str,
    option: str,
    label: str,
    findings: List[str],
) -> str:
    value = str(getattr(args, attr, '') or '').strip()
    if not value:
        findings.append('{}: {} is required'.format(label, option))
    return value


def _validated_record_location(
    location: Optional[decision_record_model.DecisionRecordLocation],
    label: str,
) -> decision_record_model.DecisionRecordLocation:
    if location is None:
        message = '{} location was not resolved after validation'.format(label)
        raise RuntimeError(message)
    return location


def _supersede_shape_findings(
    old_id: str,
    old_location: decision_record_model.DecisionRecordLocation,
    new_id: str,
    new_location: decision_record_model.DecisionRecordLocation,
) -> List[str]:
    findings: List[str] = []
    if old_id == new_id:
        findings.append('supersede: old and replacement record must differ')
    if old_location.kind != new_location.kind:
        findings.append(
            'supersede: {} and {} must be in the same decision family'.format(old_id, new_id)
        )
    old_fields = DECISION_RECORDS.metadata_fields(DECISION_RECORDS.read_record_text(old_location))
    new_fields = DECISION_RECORDS.metadata_fields(DECISION_RECORDS.read_record_text(new_location))
    if old_location.folder != 'accepted':
        findings.append('{}: only accepted records can be superseded'.format(old_id))
    if new_location.folder != 'accepted':
        findings.append('{}: replacement record must be accepted'.format(new_id))
    if _normalize_status(old_fields.get('Status', '')) != 'Accepted':
        findings.append('{}: old record status must be Accepted before supersession'.format(old_id))
    if _normalize_status(new_fields.get('Status', '')) != 'Accepted':
        findings.append('{}: replacement record status must be Accepted'.format(new_id))
    return findings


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
) -> List[str]:
    findings: List[str] = []
    if version and not DECISION_RECORDS.VERSION_RE.match(version):
        findings.append('{}: --version must use major.minor form'.format(record_id))
    if from_version and not DECISION_RECORDS.VERSION_RE.match(from_version):
        findings.append('{}: --from-version must use major.minor form'.format(record_id))
    if change_date and not DECISION_RECORDS.DATE_RE.match(change_date):
        findings.append('{}: --change-date must use YYYY-MM-DD'.format(record_id))
    if review_date and not DECISION_RECORDS.DATE_RE.match(review_date):
        findings.append('{}: --review-date must use YYYY-MM-DD'.format(record_id))
    if (
        change_date
        and review_date
        and DECISION_RECORDS.DATE_RE.match(change_date)
        and DECISION_RECORDS.DATE_RE.match(review_date)
        and review_date < change_date
    ):
        findings.append(
            '{}: --review-date must not be earlier than --change-date'.format(record_id)
        )
    if change_class not in CHANGE_CLASSES:
        findings.append('{}: --change-class {} is not allowed'.format(record_id, change_class))
    current_version = str(fields.get('Decision Version', '') or '')
    if from_version and current_version and from_version != current_version:
        findings.append(
            '{}: --from-version {} must match current Decision Version {}'.format(
                record_id,
                from_version,
                current_version,
            )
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
            '{}: --version {} must be greater than current Decision Version {}'.format(
                record_id,
                version,
                current_version,
            )
        )
    if version and version in {row.version for row in ledger_rows}:
        findings.append(
            '{}: --version {} already exists in Decision Change Ledger'.format(record_id, version)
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
            '{}: --change-date {} must not be earlier than current Decision Change Date {}'.format(
                record_id,
                change_date,
                current_date,
            )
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
    if authority_delta and is_generic_authority_delta(authority_delta):
        findings.append(
            '{}: --authority-delta must describe the concrete authority change'.format(record_id)
        )
    if evidence and is_generic_ledger_evidence(evidence):
        findings.append(
            '{}: --evidence must reference concrete body, spec, proof, or review evidence'.format(
                record_id
            )
        )
    elif evidence and is_underspecific_ledger_evidence(evidence):
        findings.append(
            '{}: --evidence must not point only at a broad record section'.format(record_id)
        )
    elif evidence:
        findings.extend(
            ledger_evidence_reference_findings(
                root=root,
                record_path=record_path,
                record_text=record_text,
                evidence=evidence,
                label='{}: --evidence'.format(record_id),
            )
        )
    return findings


def _render_superseded_old_record(
    text: str,
    *,
    old_location: decision_record_model.DecisionRecordLocation,
    new_id: str,
    version: str,
    change_date: str,
    review_date: str,
    authority_delta: str,
    evidence: str,
) -> str:
    next_text = DECISION_RECORDS.replace_metadata_field(text, 'Status', 'Superseded')
    next_text = DECISION_RECORDS.replace_metadata_field(next_text, 'Superseded By', new_id)
    next_text = DECISION_RECORDS.replace_metadata_field(next_text, 'Decision Version', version)
    next_text = DECISION_RECORDS.replace_metadata_field(
        next_text, 'Decision Change Date', change_date
    )
    next_text = DECISION_RECORDS.replace_metadata_field(
        next_text, 'Record Review Date', review_date
    )
    next_text = DECISION_RECORDS.replace_frontmatter(next_text, location=old_location)
    return DECISION_RECORDS.prepend_ledger_row(
        next_text,
        version=version,
        change_date=change_date,
        change_class='Superseded',
        authority_delta=authority_delta,
        evidence=evidence,
    )


def _render_superseding_new_record(
    text: str,
    *,
    new_location: decision_record_model.DecisionRecordLocation,
    old_id: str,
) -> str:
    fields = DECISION_RECORDS.metadata_fields(text)
    existing = DECISION_RECORDS.metadata_record_ids(fields.get('Supersedes', ''), new_location.kind)
    next_text = DECISION_RECORDS.replace_metadata_record_ids(
        text, 'Supersedes', [*existing, old_id]
    )
    return DECISION_RECORDS.replace_frontmatter(next_text, location=new_location)


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]
