"""Decision-record structural conflict checks.

Responsibility: detect ADR/DEC contradictions that span status, ledger, path, and supersession.
Usage: invoked by ``di-effect docs check quality decision-conflicts`` and closeout reports.
Boundary: blocking structural conflicts only; broad authority classification lives in boundary checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_RECORD_ID_PARTS = 2

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run ADR/DEC structural conflict validation."""
    del args
    root = repo_root()
    findings = decision_conflict_findings(root)
    return emit_findings(
        'Decision conflicts',
        findings,
        success_detail='ADR/DEC structural conflict detector found no blocking conflicts',
        hint='Resolve status, ledger, path, and supersession contradictions before closeout.',
    )


def decision_conflict_findings(root: Path) -> List[str]:
    """Return blocking ADR/DEC structural conflict findings."""
    records = _records(root)
    findings: List[str] = []
    findings.extend(_duplicate_id_findings(records))
    findings.extend(_path_status_findings(records))
    findings.extend(_ledger_status_findings(records))
    findings.extend(_supersession_conflict_findings(records))
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


class _ConflictRecord(NamedTuple):
    record_id: str
    status: str
    folder: str
    path: Path
    rel_path: str
    latest_class: str
    supersedes: Set[str]
    superseded_by: Set[str]


def _records(root: Path) -> List[_ConflictRecord]:
    records: List[_ConflictRecord] = []
    for family in decision_record_families(root):
        spec = family.metadata
        for path in DECISION_RECORDS.all_record_paths(root, spec):
            text = read_text(path, encoding='utf-8')
            fields = DECISION_RECORDS.metadata_fields(text)
            rows = DECISION_RECORDS.ledger_rows(text)
            records.append(
                _ConflictRecord(
                    record_id=_record_id_from_path(path, spec.prefix),
                    status=_normalize_status(fields.get('Status', '')),
                    folder=_folder_name(path, spec.accepted_root, spec.archive_root),
                    path=path,
                    rel_path=DECISION_RECORDS.format_path(root, path),
                    latest_class=rows[0].change_class if rows else '',
                    supersedes=set(
                        DECISION_RECORDS.metadata_record_ids(
                            fields.get('Supersedes', ''), spec.prefix
                        )
                    ),
                    superseded_by=set(
                        DECISION_RECORDS.metadata_record_ids(
                            fields.get('Superseded By', ''), spec.prefix
                        )
                    ),
                )
            )
    return records


def _duplicate_id_findings(records: Sequence[_ConflictRecord]) -> List[str]:
    findings: List[str] = []
    by_id: Dict[str, List[_ConflictRecord]] = {}
    for record in records:
        by_id.setdefault(record.record_id, []).append(record)
    for record_id, matches in sorted(by_id.items()):
        if len(matches) > 1:
            paths = ', '.join(record.rel_path for record in matches)
            findings.append(
                f'{record_id}: decision id is present at multiple primary paths: {paths}'
            )
    return findings


def _path_status_findings(records: Sequence[_ConflictRecord]) -> List[str]:
    findings: List[str] = []
    for record in records:
        if record.folder == 'accepted' and record.status != 'Accepted':
            findings.append(f'{record.rel_path}: accepted-path record status must be Accepted')
        if record.folder == 'archive' and record.status != 'Superseded':
            findings.append(f'{record.rel_path}: archive-path record status must be Superseded')
    return findings


def _ledger_status_findings(records: Sequence[_ConflictRecord]) -> List[str]:
    findings: List[str] = []
    for record in records:
        if record.status == 'Accepted' and record.latest_class == 'Superseded':
            findings.append(f'{record.rel_path}: accepted record latest ledger class is Superseded')
        if record.status == 'Superseded' and record.latest_class != 'Superseded':
            findings.append(
                f'{record.rel_path}: superseded record latest ledger class must be Superseded'
            )
    return findings


def _supersession_conflict_findings(records: Sequence[_ConflictRecord]) -> List[str]:
    by_id = {record.record_id: record for record in records}
    findings: List[str] = []
    for record in records:
        if record.status == 'Accepted' and record.superseded_by:
            findings.append(f'{record.rel_path}: accepted record declares Superseded By')
        if record.status == 'Superseded' and not record.superseded_by:
            findings.append(f'{record.rel_path}: superseded record is missing Superseded By')
        for old_id in sorted(record.supersedes):
            old = by_id.get(old_id)
            if old is not None and old.status != 'Superseded':
                findings.append(f'{record.rel_path}: Supersedes target {old_id} is still active')
        for new_id in sorted(record.superseded_by):
            new = by_id.get(new_id)
            if new is not None and new.status != 'Accepted':
                findings.append(
                    f'{record.rel_path}: Superseded By target {new_id} is not an accepted record'
                )
    return findings


def _folder_name(path: Path, accepted_root: Path, archive_root: Path) -> str:
    parts = set(path.parts)
    if accepted_root.name in parts:
        return 'accepted'
    if archive_root.name in parts:
        return 'archive'
    return ''


def _record_id_from_path(path: Path, prefix: str) -> str:
    stem = path.name.split('-', 2)
    if len(stem) >= _RECORD_ID_PARTS and stem[1].isdigit():
        return f'{prefix}-{stem[1]}'
    return f'{prefix}-000'


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]
