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
import di_effect_tooling.docs.quality.decisions.structural.conflicts as decision_conflicts_runtime
import di_effect_tooling.docs.quality.version_history as version_history_runtime
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.ledger.semantics import normalize_bump
from di_effect_tooling.docs.decisions.lifecycle._authoring_preflight import (
    authoring_preflight_bullets,
)
from di_effect_tooling.docs.decisions.lifecycle._supersede_semantics import SupersedeSemanticRequest
from di_effect_tooling.docs.decisions.lifecycle._supersede_semantics import supersede_semantic_plan
from di_effect_tooling.docs.decisions.lifecycle.transaction import TextDelete
from di_effect_tooling.docs.decisions.lifecycle.transaction import TextUpdate
from di_effect_tooling.docs.decisions.lifecycle.transaction import apply_text_updates
from di_effect_tooling.docs.decisions.lifecycle.transaction import emit_text_plan_report
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions._decision_ledger import (
    decision_change_ledger_findings,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.artifacts import (
    plan_decision_artifact_updates,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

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
        findings.append(f'supersede: unknown old decision record: {old_id}')
    if new_location is None:
        findings.append(f'supersede: unknown replacement decision record: {new_id}')
    from_version = _required_arg(args, 'from_version', '--from-version', old_id, findings)
    change_date = _required_arg(args, 'change_date', '--change-date', old_id, findings)
    review_date = _required_arg(args, 'review_date', '--review-date', old_id, findings)
    authority_delta = _required_arg(args, 'authority_delta', '--authority-delta', old_id, findings)
    evidence = _required_arg(args, 'evidence', '--evidence', old_id, findings)
    bump = normalize_bump(getattr(args, 'bump', None))
    version = ''
    impact = ''
    if old_location is not None and new_location is not None:
        findings.extend(_supersede_shape_findings(old_id, old_location, new_id, new_location))
    version, impact = supersede_semantic_plan(
        root,
        args,
        SupersedeSemanticRequest(
            old_id=old_id,
            old_location=old_location,
            from_version=from_version,
            change_date=change_date,
            review_date=review_date,
            authority_delta=authority_delta,
            evidence=evidence,
            bump=bump,
        ),
        findings=findings,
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
        impact=impact,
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
                f'{old_id}: generated supersession would violate decision-ledger quality',
                *generated_findings,
            ],
        )
    archive_path = root / old_location.spec.archive_root / old_location.path.name
    if archive_path.exists() and archive_path.resolve() != old_location.path.resolve():
        return emit_findings(
            'Decision supersede',
            [
                f'{old_id}: archive target already exists: {DECISION_RECORDS.format_path(root, archive_path)}'
            ],
        )
    delete_updates = _delete_updates([old_location.path], skip_paths=[archive_path])
    artifact_updates = []
    artifact_findings: List[str] = []
    if bool(getattr(args, 'refresh_derived', True)):
        artifact_updates, artifact_findings = plan_decision_artifact_updates(
            root=root,
            record_overrides={
                archive_path.resolve(): next_old,
                new_location.path.resolve(): next_new,
            },
            record_deletions=[delete.path for delete in delete_updates],
        )
    if artifact_findings:
        return emit_findings(
            'Decision supersede',
            [
                f'{old_id}: generated artifact refresh would violate decision-artifact boundaries',
                *artifact_findings,
            ],
        )
    text_updates = [
        TextUpdate(
            path=archive_path,
            before=_existing_text(archive_path),
            after=next_old,
        ),
        TextUpdate(path=new_location.path, before=new_text, after=next_new),
        *[
            TextUpdate(path=update.path, before=update.before, after=update.after)
            for update in artifact_updates
        ],
    ]
    text_updates = [update for update in text_updates if update.before != update.after]
    if bool(getattr(args, 'dry_run', False)):
        emit_text_plan_report(
            'Decision supersede dry-run',
            root=root,
            updates=text_updates,
            deletes=delete_updates,
            rows=[
                ('Record', old_id),
                ('Replacement', new_id),
                ('From Version', from_version),
                ('To Version', version),
            ],
            preflight_bullets=authoring_preflight_bullets(root, artifact_updates),
            report_type='decision_supersede_dry_run',
        )
        return emit_findings(
            'Decision supersede',
            [],
            success_detail=f'{old_id} dry-run: {len(text_updates) + len(delete_updates)} file(s) planned',
        )
    apply_text_updates(text_updates, deletes=delete_updates)
    return emit_findings(
        'Decision supersede',
        [],
        success_detail=f'{old_id} superseded by {new_id}; precheck: {len(artifact_updates)} derived artifact(s) planned',
    )


def run_archive(args: object) -> int:
    """Move an already superseded primary decision record into its archive directory."""
    root = repo_root()
    record_id = DECISION_RECORDS.normalize_record_id(str(getattr(args, 'record_id', '') or ''))
    location = DECISION_RECORDS.locate_record(root, record_id)
    if location is None:
        return emit_findings('Decision archive', [f'archive: unknown decision record: {record_id}'])
    text = DECISION_RECORDS.read_record_text(location)
    fields = DECISION_RECORDS.metadata_fields(text)
    findings: List[str] = []
    if location.folder == 'archive':
        return emit_findings(
            'Decision archive',
            [],
            success_detail=f'{record_id} already archived at {DECISION_RECORDS.format_path(root, location.path)}',
        )
    if _normalize_status(fields.get('Status', '')) != 'Superseded':
        findings.append(f'{record_id}: use `di-effect docs decision supersede` before archive')
    if not fields.get('Superseded By', '').strip():
        findings.append(f'{record_id}: archived decision records must declare Superseded By')
    if findings:
        return emit_findings('Decision archive', findings)
    archive_path = root / location.spec.archive_root / location.path.name
    if archive_path.exists() and archive_path.resolve() != location.path.resolve():
        return emit_findings(
            'Decision archive',
            [
                f'{record_id}: archive target already exists: {DECISION_RECORDS.format_path(root, archive_path)}'
            ],
        )
    delete_updates = _delete_updates([location.path], skip_paths=[archive_path])
    artifact_updates = []
    artifact_findings: List[str] = []
    if bool(getattr(args, 'refresh_derived', True)):
        artifact_updates, artifact_findings = plan_decision_artifact_updates(
            root=root,
            record_overrides={archive_path.resolve(): text},
            record_deletions=[delete.path for delete in delete_updates],
        )
    if artifact_findings:
        return emit_findings(
            'Decision archive',
            [
                f'{record_id}: generated artifact refresh would violate decision-artifact boundaries',
                *artifact_findings,
            ],
        )
    text_updates = [
        TextUpdate(
            path=archive_path,
            before=_existing_text(archive_path),
            after=text,
        ),
        *[
            TextUpdate(path=update.path, before=update.before, after=update.after)
            for update in artifact_updates
        ],
    ]
    text_updates = [update for update in text_updates if update.before != update.after]
    if bool(getattr(args, 'dry_run', False)):
        emit_text_plan_report(
            'Decision archive dry-run',
            root=root,
            updates=text_updates,
            deletes=delete_updates,
            rows=[
                ('Record', record_id),
                ('Path', DECISION_RECORDS.format_path(root, archive_path)),
            ],
            preflight_bullets=authoring_preflight_bullets(root, artifact_updates),
            report_type='decision_archive_dry_run',
        )
        return emit_findings(
            'Decision archive',
            [],
            success_detail=f'{record_id} dry-run: {len(text_updates) + len(delete_updates)} file(s) planned',
        )
    apply_text_updates(text_updates, deletes=delete_updates)
    return emit_findings(
        'Decision archive',
        [],
        success_detail=f'{record_id} archived at {DECISION_RECORDS.format_path(root, archive_path)}; precheck: {len(artifact_updates)} derived artifact(s) planned',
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
        decision_conflicts_runtime.run(RuntimeNamespace()),
        decision_artifacts_runtime.run(artifact_args),
        decision_family_symmetry_runtime.run(RuntimeNamespace()),
        decision_boundary_runtime.run(RuntimeNamespace()),
        version_history_runtime.run(version_args),
    ]
    return 1 if any(exit_code for exit_code in exit_codes) else 0


# ============================================================================
# Private Helpers
# ============================================================================


def _existing_text(path: Path) -> str:
    return read_text(path, encoding='utf-8') if path.is_file() else ''


def _delete_updates(
    paths: Sequence[Path],
    *,
    skip_paths: Sequence[Path] = (),
) -> List[TextDelete]:
    skip = {path.resolve() for path in skip_paths}
    deletes: List[TextDelete] = []
    for path in paths:
        if path.resolve() in skip:
            continue
        deletes.append(
            TextDelete(
                path=path,
                before=_existing_text(path),
            )
        )
    return deletes


def _required_arg(
    args: object,
    attr: str,
    option: str,
    label: str,
    findings: List[str],
) -> str:
    value = str(getattr(args, attr, '') or '').strip()
    if not value:
        findings.append(f'{label}: {option} is required')
    return value


def _validated_record_location(
    location: Optional[decision_record_model.DecisionRecordLocation],
    label: str,
) -> decision_record_model.DecisionRecordLocation:
    if location is None:
        message = f'{label} location was not resolved after validation'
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
        findings.append(f'supersede: {old_id} and {new_id} must be in the same decision family')
    old_fields = DECISION_RECORDS.metadata_fields(DECISION_RECORDS.read_record_text(old_location))
    new_fields = DECISION_RECORDS.metadata_fields(DECISION_RECORDS.read_record_text(new_location))
    if old_location.folder != 'accepted':
        findings.append(f'{old_id}: only accepted records can be superseded')
    if new_location.folder != 'accepted':
        findings.append(f'{new_id}: replacement record must be accepted')
    if _normalize_status(old_fields.get('Status', '')) != 'Accepted':
        findings.append(f'{old_id}: old record status must be Accepted before supersession')
    if _normalize_status(new_fields.get('Status', '')) != 'Accepted':
        findings.append(f'{new_id}: replacement record status must be Accepted')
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
    impact: str,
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
        impact=impact,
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
