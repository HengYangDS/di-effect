"""Decision-record metadata and navigation consistency checks.

Responsibility: validate ADR/DEC primary-record metadata, change ledgers, and navigation coverage.
Usage: imported by concrete decision-record quality command runtimes.
Boundary: read-only decision-record analysis; CLI binding lives in docs.checks.commands.quality.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence as RuntimeSequence
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.decisions._decision_ledger import (
    decision_change_ledger_findings,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_DEPRECATED_FIELDS = ('Updated', 'Latest Version', 'Last Updated')
_MIN_TABLE_CELLS = 2

# ============================================================================
# Public API
# ============================================================================


class DecisionRecordMetadataSpec(NamedTuple):
    """Concrete decision-record metadata rules for one record family."""

    prefix: str
    root: Path
    accepted_root: Path
    archive_root: Path
    readme_path: Path
    index_path: Optional[Path]
    dependency_map_path: Optional[Path]
    required_fields: Tuple[str, ...]
    frontmatter_id_required: bool
    frontmatter_kind_required: bool
    frontmatter_status_required: bool
    frontmatter_decision_version_required: bool
    frontmatter_decision_changed_required: bool
    frontmatter_record_reviewed_required: bool
    readme_covers_all_records: bool


def run_decision_record_metadata(
    args: object,
    *,
    spec: DecisionRecordMetadataSpec,
    title: str,
) -> int:
    """Run metadata validation over one decision-record family."""
    root = repo_root()
    raw_paths = getattr(args, 'paths', None)
    selected_paths = selected_markdown_paths(raw_paths, default_root=spec.root)
    primary_files = _selected_primary_record_files(root, spec, selected_paths, raw_paths)
    all_primary_files = _all_primary_record_files(root, spec)
    accepted_ids = _ids_from_files(root / spec.accepted_root, spec.prefix)
    all_ids = _ids_from_primary_files(all_primary_files, spec.prefix)

    findings: List[str] = []
    for path in primary_files:
        findings.extend(_primary_record_findings(root, spec, path))

    if _should_check_navigation(raw_paths, selected_paths, root / spec.readme_path):
        readme_ids = all_ids if spec.readme_covers_all_records else accepted_ids
        findings.extend(
            _coverage_findings(
                root / spec.readme_path,
                ids=readme_ids,
                label='{} README coverage'.format(spec.prefix),
                prefix=spec.prefix,
            )
        )
    if spec.index_path and _should_check_navigation(
        raw_paths, selected_paths, root / spec.index_path
    ):
        findings.extend(
            _coverage_findings(
                root / spec.index_path,
                ids=all_ids,
                label='{} index primary-record coverage'.format(spec.prefix),
                prefix=spec.prefix,
            )
        )
    if spec.dependency_map_path and _should_check_navigation(
        raw_paths,
        selected_paths,
        root / spec.dependency_map_path,
    ):
        findings.extend(
            _dependency_map_findings(
                root / spec.dependency_map_path,
                all_ids,
                prefix=spec.prefix,
            )
        )

    return emit_findings(
        title,
        findings,
        success_detail='{} {} primary file(s) checked'.format(len(primary_files), spec.prefix),
        hint='Keep decision-record metadata, change ledgers, indexes, and maps in sync.',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _primary_record_findings(
    root: Path,
    spec: DecisionRecordMetadataSpec,
    path: Path,
) -> List[str]:
    rel = _format_path(root, path)
    text = read_text(path, encoding='utf-8')
    findings: List[str] = []
    filename_match = _filename_re(spec.prefix).match(path.name)
    if not filename_match:
        return [
            '{}: {} primary filename must be {}-###-slug.md'.format(
                rel,
                spec.prefix,
                spec.prefix.lower(),
            )
        ]
    expected_id = filename_match.group(1)
    heading = _heading_re(spec.prefix).search(text)
    if heading is None:
        findings.append(
            '{}: missing H1 in form "# {}-{}: Title"'.format(
                rel,
                spec.prefix,
                expected_id,
            )
        )
    elif heading.group(1) != expected_id:
        findings.append(
            '{}: H1 {} id {}-{} does not match filename {}-{}'.format(
                rel,
                spec.prefix,
                spec.prefix,
                heading.group(1),
                spec.prefix,
                expected_id,
            )
        )

    fields = _metadata_fields(text)
    frontmatter = _frontmatter_fields(text)
    findings.extend(_frontmatter_findings(rel, spec, path, frontmatter, fields))
    findings.extend(_required_field_findings(rel, spec.required_fields, fields))
    findings.extend(_deprecated_field_findings(rel, fields))
    findings.extend(_date_field_findings(rel, fields))
    findings.extend(_status_findings(rel, path, spec, fields))
    findings.extend(decision_change_ledger_findings(rel, text, fields))
    return findings


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        name = match.group('name').strip()
        value = match.group('value').strip()
        if name not in fields:
            fields[name] = value
    return fields


def _frontmatter_fields(text: str) -> Dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return {}
    fields: Dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == '---':
            break
        if line.startswith((' ', '\t')) or ':' not in line:
            continue
        name, value = line.split(':', 1)
        fields[name.strip().lower()] = _clean_frontmatter_scalar(value)
    return fields


def _clean_frontmatter_scalar(value: str) -> str:
    token = value.strip()
    if token in {'', "''", '""'}:
        return ''
    if (token.startswith("'") and token.endswith("'")) or (
        token.startswith('"') and token.endswith('"')
    ):
        return token[1:-1].strip()
    return token


def _frontmatter_findings(
    rel: str,
    spec: DecisionRecordMetadataSpec,
    path: Path,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
) -> List[str]:
    findings: List[str] = []
    if spec.frontmatter_id_required:
        expected_id = '{}-{}'.format(spec.prefix, path.stem.split('-', 1)[1])
        declared_id = frontmatter.get('id', '')
        if declared_id != expected_id:
            findings.append('{}: frontmatter id must be {}'.format(rel, expected_id))
    if spec.frontmatter_kind_required:
        declared_kind = frontmatter.get('kind', '')
        if declared_kind != spec.prefix:
            findings.append('{}: frontmatter kind must be {}'.format(rel, spec.prefix))
    findings.extend(_frontmatter_status_findings(rel, spec, frontmatter, fields))
    findings.extend(_frontmatter_decision_version_findings(rel, spec, frontmatter, fields))
    findings.extend(_frontmatter_decision_changed_findings(rel, spec, frontmatter, fields))
    findings.extend(_frontmatter_record_reviewed_findings(rel, spec, frontmatter, fields))
    findings.extend(_frontmatter_deprecated_findings(rel, frontmatter))
    return findings


def _frontmatter_status_findings(
    rel: str,
    spec: DecisionRecordMetadataSpec,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
) -> List[str]:
    if not spec.frontmatter_status_required:
        return []
    declared_status = _normalize_status(frontmatter.get('status', ''))
    metadata_status = _normalize_status(fields.get('Status', ''))
    if not declared_status:
        return ['{}: frontmatter status must be declared'.format(rel)]
    if metadata_status and declared_status != metadata_status:
        return [
            '{}: frontmatter status {} does not match metadata Status {}'.format(
                rel,
                declared_status,
                metadata_status,
            )
        ]
    return []


def _frontmatter_decision_version_findings(
    rel: str,
    spec: DecisionRecordMetadataSpec,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
) -> List[str]:
    if not spec.frontmatter_decision_version_required:
        return []
    declared_version = frontmatter.get('decision_version', '')
    decision_version = fields.get('Decision Version', '')
    if not declared_version:
        return ['{}: frontmatter decision_version must be declared'.format(rel)]
    if decision_version and declared_version != decision_version:
        return [
            '{}: frontmatter decision_version {} does not match metadata Decision Version {}'.format(
                rel,
                declared_version,
                decision_version,
            )
        ]
    return []


def _frontmatter_decision_changed_findings(
    rel: str,
    spec: DecisionRecordMetadataSpec,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
) -> List[str]:
    if not spec.frontmatter_decision_changed_required:
        return []
    frontmatter_changed = frontmatter.get('decision_changed', '')
    decision_changed = fields.get('Decision Change Date', '')
    if not frontmatter_changed:
        return ['{}: frontmatter decision_changed must be declared'.format(rel)]
    if decision_changed and frontmatter_changed != decision_changed:
        return [
            '{}: frontmatter decision_changed {} does not match Decision Change Date {}'.format(
                rel,
                frontmatter_changed,
                decision_changed,
            )
        ]
    return []


def _frontmatter_record_reviewed_findings(
    rel: str,
    spec: DecisionRecordMetadataSpec,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
) -> List[str]:
    if not spec.frontmatter_record_reviewed_required:
        return []
    frontmatter_reviewed = frontmatter.get('record_reviewed', '')
    record_reviewed = fields.get('Record Review Date', '')
    if not frontmatter_reviewed:
        return ['{}: frontmatter record_reviewed must be declared'.format(rel)]
    if record_reviewed and frontmatter_reviewed != record_reviewed:
        return [
            '{}: frontmatter record_reviewed {} does not match Record Review Date {}'.format(
                rel,
                frontmatter_reviewed,
                record_reviewed,
            )
        ]
    return []


def _frontmatter_deprecated_findings(rel: str, frontmatter: Dict[str, str]) -> List[str]:
    if 'updated' not in frontmatter:
        return []
    return ['{}: frontmatter updated is deprecated; use decision_changed'.format(rel)]


def _required_field_findings(
    rel: str,
    required_fields: Sequence[str],
    fields: Dict[str, str],
) -> List[str]:
    findings: List[str] = []
    for field in required_fields:
        if not fields.get(field):
            findings.append('{}: missing required metadata field "{}"'.format(rel, field))
    return findings


def _deprecated_field_findings(rel: str, fields: Dict[str, str]) -> List[str]:
    findings: List[str] = []
    for field in _DEPRECATED_FIELDS:
        if field in fields:
            findings.append(
                '{}: metadata field "{}" is deprecated for primary decision records'.format(
                    rel,
                    field,
                )
            )
    return findings


def _date_field_findings(rel: str, fields: Dict[str, str]) -> List[str]:
    findings: List[str] = []
    for field in ('Decision Date', 'Decision Change Date', 'Record Review Date'):
        value = fields.get(field, '')
        if value and not _DATE_RE.match(value):
            findings.append('{}: {} must use YYYY-MM-DD'.format(rel, field))
    decision_changed = fields.get('Decision Change Date', '')
    record_reviewed = fields.get('Record Review Date', '')
    if (
        _DATE_RE.match(decision_changed)
        and _DATE_RE.match(record_reviewed)
        and record_reviewed < decision_changed
    ):
        findings.append(
            '{}: Record Review Date {} must not be earlier than Decision Change Date {}'.format(
                rel,
                record_reviewed,
                decision_changed,
            )
        )
    return findings


def _status_findings(
    rel: str,
    path: Path,
    spec: DecisionRecordMetadataSpec,
    fields: Dict[str, str],
) -> List[str]:
    status = _normalize_status(fields.get('Status', ''))
    parts = path.parts
    if spec.accepted_root.name in parts and status != 'Accepted':
        return ['{}: accepted {} status must be Accepted'.format(rel, spec.prefix)]
    if spec.archive_root.name in parts and status != 'Superseded':
        return ['{}: archived {} status must be Superseded'.format(rel, spec.prefix)]
    return []


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]


def _coverage_findings(
    path: Path,
    *,
    ids: Sequence[str],
    label: str,
    prefix: str,
) -> List[str]:
    if not path.is_file():
        return ['{}: missing {}'.format(_format_path(repo_root(), path), label)]
    text = read_text(path, encoding='utf-8')
    present = set(_canonical_record_ids(text, prefix))
    findings = []
    for record_id in ids:
        if record_id not in present:
            findings.append(
                '{}: missing {} for {}'.format(_format_path(repo_root(), path), label, record_id)
            )
    return findings


def _dependency_map_findings(path: Path, ids: Sequence[str], *, prefix: str) -> List[str]:
    root = repo_root()
    rel = _format_path(root, path)
    if not path.is_file():
        return ['{}: missing {} dependency map'.format(rel, prefix)]
    row_ids: List[str] = []
    referenced_ids = set()
    for line in read_lines(path, encoding='utf-8'):
        row_id, references = _dependency_map_row(line, prefix)
        if row_id is None:
            continue
        row_ids.append(row_id)
        referenced_ids.update(references)
    row_set = set(row_ids)
    known_ids = set(ids)
    findings = []
    for record_id in ids:
        if record_id not in row_set:
            findings.append('{}: missing dependency-map row for {}'.format(rel, record_id))
    for record_id in sorted(row_set.difference(known_ids)):
        findings.append('{}: dependency-map row references unknown {}'.format(rel, record_id))
    for record_id in sorted(referenced_ids.difference(known_ids)):
        findings.append('{}: dependency-map references unknown {}'.format(rel, record_id))
    return findings


def _dependency_map_row(line: str, prefix: str) -> Tuple[Optional[str], List[str]]:
    if not line.startswith('|') or set(line.replace('|', '').strip()) <= {'-', ' ', ':'}:
        return None, []
    cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
    if len(cells) < _MIN_TABLE_CELLS or cells[0].lower() == prefix.lower():
        return None, []
    row_id = _first_record_id(cells[0], prefix)
    if row_id is None:
        return None, []
    references = _canonical_record_ids('|'.join(cells[1:]), prefix)
    return row_id, references


def _selected_primary_record_files(
    root: Path,
    spec: DecisionRecordMetadataSpec,
    selected_paths: Sequence[Path],
    raw_paths: object,
) -> List[Path]:
    if not raw_paths:
        return _all_primary_record_files(root, spec)
    selected_set = {path.resolve() for path in selected_paths}
    selector_roots = _resolved_selectors(root, raw_paths)
    return [
        path
        for path in _all_primary_record_files(root, spec)
        if path.resolve() in selected_set
        or any(
            selector == path.resolve() or selector in path.resolve().parents
            for selector in selector_roots
        )
    ]


def _all_primary_record_files(root: Path, spec: DecisionRecordMetadataSpec) -> List[Path]:
    files = list((root / spec.accepted_root).glob('{}-*.md'.format(spec.prefix.lower())))
    files.extend((root / spec.archive_root).glob('{}-*.md'.format(spec.prefix.lower())))
    return sorted(path for path in files if path.is_file())


def _ids_from_files(directory: Path, prefix: str) -> List[str]:
    return _ids_from_primary_files(sorted(directory.glob('{}-*.md'.format(prefix.lower()))), prefix)


def _ids_from_primary_files(files: Iterable[Path], prefix: str) -> List[str]:
    ids = []
    filename_re = _filename_re(prefix)
    for path in files:
        match = filename_re.match(path.name)
        if match:
            ids.append('{}-{}'.format(prefix, match.group(1)))
    return sorted(set(ids))


def _should_check_navigation(raw_paths: object, selected_paths: Sequence[Path], path: Path) -> bool:
    if not raw_paths:
        return True
    resolved = path.resolve()
    return resolved in {item.resolve() for item in selected_paths}


def _resolved_selectors(root: Path, raw_paths: object) -> List[Path]:
    selectors = []
    for raw_path in _raw_path_items(raw_paths):
        path = raw_path if isinstance(raw_path, Path) else Path(str(raw_path))
        if any(char in path.as_posix() for char in '*?['):
            continue
        resolved = path if path.is_absolute() else root / path
        selectors.append(resolved.resolve())
    return selectors


def _raw_path_items(raw_paths: object) -> Tuple[object, ...]:
    if raw_paths is None:
        return ()
    if isinstance(raw_paths, (str, bytes, Path)):
        return (raw_paths,)
    if isinstance(raw_paths, RuntimeSequence):
        return tuple(raw_paths)
    return (raw_paths,)


def _canonical_record_ids(text: str, prefix: str) -> List[str]:
    return [
        '{}-{}'.format(prefix, match.group(1)) for match in _record_id_re(prefix).finditer(text)
    ]


def _first_record_id(text: str, prefix: str) -> Optional[str]:
    match = _record_id_re(prefix).search(text)
    if match is None:
        return None
    return '{}-{}'.format(prefix, match.group(1))


def _filename_re(prefix: str) -> Pattern[str]:
    return re.compile(r'{}-(\d{{3}})-[a-z0-9-]+\.md$'.format(prefix.lower()))


def _heading_re(prefix: str) -> Pattern[str]:
    return re.compile(r'^#\s+{}-(\d{{3}}):\s+(.+?)\s*$'.format(prefix), re.MULTILINE)


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(r'{}-(\d{{3}})'.format(prefix), re.IGNORECASE)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
