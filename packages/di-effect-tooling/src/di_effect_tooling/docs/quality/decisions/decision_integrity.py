"""Cross-family ADR/DEC integrity checks.

Responsibility: validate decision-record supersession, registry role, and cross-record invariants.
Usage: invoked by ``di-effect docs check quality decision-integrity``.
Boundary: read-only decision-record system analysis; per-family metadata checks live separately.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Set

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    decision_record_metadata_specs,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
_REGISTRY_PATH = Path('docs/_meta/registry.toml')

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run cross-family decision-record integrity validation."""
    del args
    root = repo_root()
    records = _collect_records(root, decision_record_metadata_specs(root))
    registry_rows = _registry_rows(root)
    findings: List[str] = []
    findings.extend(_record_shape_findings(records))
    findings.extend(_registry_findings(records, registry_rows))
    findings.extend(_supersession_findings(records))
    return emit_findings(
        'Decision integrity',
        findings,
        success_detail=f'{len(records)} decision record(s) checked',
        hint='Keep ADR/DEC status, registry role, and supersession graph converged.',
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _DecisionRecord(NamedTuple):
    record_id: str
    prefix: str
    path: Path
    rel_path: str
    registry_path: str
    status: str
    decision_version: str
    supersedes: Set[str]
    superseded_by: Set[str]


def _collect_records(
    root: Path,
    specs: Sequence[DecisionRecordMetadataSpec],
) -> Dict[str, _DecisionRecord]:
    records: Dict[str, _DecisionRecord] = {}
    for spec in specs:
        for path in _primary_paths(root, spec):
            record = _record_from_path(root, spec, path)
            records[record.record_id] = record
    return records


def _primary_paths(root: Path, spec: DecisionRecordMetadataSpec) -> List[Path]:
    paths = list((root / spec.accepted_root).glob(f'{spec.prefix.lower()}-*.md'))
    paths.extend((root / spec.archive_root).glob(f'{spec.prefix.lower()}-*.md'))
    return sorted(path for path in paths if path.is_file())


def _record_from_path(root: Path, spec: DecisionRecordMetadataSpec, path: Path) -> _DecisionRecord:
    text = read_text(path, encoding='utf-8')
    fields = _metadata_fields(text)
    record_id = _record_id_from_filename(spec.prefix, path)
    return _DecisionRecord(
        record_id=record_id,
        prefix=spec.prefix,
        path=path,
        rel_path=_format_path(root, path),
        registry_path=_format_path(root / 'docs', path),
        status=_normalize_status(fields.get('Status', '')),
        decision_version=fields.get('Decision Version', ''),
        supersedes=set(_record_ids_from_text(fields.get('Supersedes', ''), spec.prefix)),
        superseded_by=set(_record_ids_from_text(fields.get('Superseded By', ''), spec.prefix)),
    )


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _record_id_from_filename(prefix: str, path: Path) -> str:
    match = re.match(rf'{prefix.lower()}-(\d{{3}})-', path.name)
    suffix = match.group(1) if match else '000'
    return f'{prefix}-{suffix}'


def _registry_rows(root: Path) -> Dict[str, dict]:
    path = root / _REGISTRY_PATH
    if not path.is_file():
        return {}
    payload = load_toml_mapping(path)
    rows: Dict[str, dict] = {}
    for row in mapping_sequence(payload.get('documents')):
        rows[str(row.get('path', ''))] = dict(row)
    return rows


def _record_shape_findings(records: Dict[str, _DecisionRecord]) -> List[str]:
    findings: List[str] = []
    for record in records.values():
        if not record.decision_version:
            findings.append(f'{record.rel_path}: missing Decision Version')
        if record.status == 'Accepted' and record.superseded_by:
            findings.append(f'{record.rel_path}: accepted record must not declare Superseded By')
        if record.status == 'Superseded' and not record.superseded_by:
            findings.append(f'{record.rel_path}: superseded record must declare Superseded By')
    return findings


def _registry_findings(
    records: Dict[str, _DecisionRecord],
    registry_rows: Dict[str, dict],
) -> List[str]:
    findings: List[str] = []
    for record in records.values():
        row = registry_rows.get(record.registry_path)
        if not row:
            findings.append(f'{record.rel_path}: missing DocOS registry row')
            continue
        if row.get('type') != 'decision':
            findings.append(f'{record.rel_path}: DocOS registry type must be decision')
        if row.get('domain') != record.prefix:
            findings.append(f'{record.rel_path}: DocOS registry domain must be {record.prefix}')
        registry_status = _normalize_status(str(row.get('status', '')))
        if registry_status and registry_status != record.status:
            findings.append(
                f'{record.rel_path}: DocOS registry status {registry_status} does not match record status {record.status}'
            )
    return findings


def _supersession_findings(records: Dict[str, _DecisionRecord]) -> List[str]:
    findings: List[str] = []
    findings.extend(_supersession_target_findings(records))
    findings.extend(_supersession_reverse_findings(records))
    findings.extend(_supersession_cycle_findings(records))
    return findings


def _supersession_target_findings(records: Dict[str, _DecisionRecord]) -> List[str]:
    findings: List[str] = []
    for record in records.values():
        for target_id in sorted(record.supersedes):
            target = records.get(target_id)
            if target is None:
                findings.append(f'{record.rel_path}: Supersedes references unknown {target_id}')
            elif target.status != 'Superseded':
                findings.append(
                    f'{record.rel_path}: Supersedes target {target_id} must be Superseded'
                )
        for target_id in sorted(record.superseded_by):
            target = records.get(target_id)
            if target is None:
                findings.append(f'{record.rel_path}: Superseded By references unknown {target_id}')
            elif target.status != 'Accepted':
                findings.append(
                    f'{record.rel_path}: Superseded By target {target_id} must be Accepted'
                )
    return findings


def _supersession_reverse_findings(records: Dict[str, _DecisionRecord]) -> List[str]:
    findings: List[str] = []
    for record in records.values():
        for old_id in sorted(record.supersedes):
            old = records.get(old_id)
            if old is not None and record.record_id not in old.superseded_by:
                findings.append(
                    f'{record.rel_path}: {record.record_id} supersedes {old_id} but reverse Superseded By is missing'
                )
        for new_id in sorted(record.superseded_by):
            new = records.get(new_id)
            if new is not None and record.record_id not in new.supersedes:
                findings.append(
                    f'{record.rel_path}: {record.record_id} is superseded by {new_id} but reverse Supersedes is missing'
                )
    return findings


def _supersession_cycle_findings(records: Dict[str, _DecisionRecord]) -> List[str]:
    findings: List[str] = []
    for record_id in sorted(records):
        seen: Set[str] = set()
        cursor = record_id
        while cursor in records:
            if cursor in seen:
                findings.append(f'{record_id}: supersession graph contains a cycle')
                break
            seen.add(cursor)
            successors = sorted(records[cursor].superseded_by)
            if not successors:
                break
            cursor = successors[0]
    return findings


def _record_ids_from_text(text: str, prefix: str) -> List[str]:
    pattern = re.compile(rf'\b{prefix}[- ]?(\d{{3}})(?:-[a-z0-9-]+)?\b', re.IGNORECASE)
    return sorted({f'{prefix}-{match.group(1)}' for match in pattern.finditer(text)})


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
