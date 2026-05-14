"""Decision-record derived artifact synchronization.

Responsibility: render and check ADR/DEC indexes and dependency maps from primary records.
Usage: invoked by ``di-effect docs check quality decision-artifacts``.
Boundary: derived Markdown block rendering only; primary record semantics stay in record files.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.quality.decisions._frontmatter_schema import decision_frontmatter_fields
from di_effect_tooling.docs.quality.decisions.adr_metadata import ADR_METADATA_SPEC
from di_effect_tooling.docs.quality.decisions.dec_metadata import DEC_METADATA_SPEC
from di_effect_tooling.docs.quality.decisions.decision_records import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_HEADING_RE = re.compile(r'^#\s+(?P<id>[A-Z]+-\d{3}):\s+(?P<title>.+?)\s*$', re.MULTILINE)
_INDEX_BEGIN = '<!-- decision-record-index:begin -->'
_INDEX_END = '<!-- decision-record-index:end -->'
_MAP_BEGIN = '<!-- decision-dependency-map:begin -->'
_MAP_END = '<!-- decision-dependency-map:end -->'
_NO_REFERENCES = '-'
_MIN_TABLE_COLUMN_WIDTH = 3


_DecisionRecord = NamedTuple(
    '_DecisionRecord',
    [
        ('record_id', str),
        ('title', str),
        ('status', str),
        ('decision_version', str),
        ('decision_changed', str),
        ('record_reviewed', str),
        ('path', Path),
        ('text', str),
    ],
)
_DecisionArtifactSpec = NamedTuple(
    '_DecisionArtifactSpec',
    [
        ('metadata', DecisionRecordMetadataSpec),
        ('index_replace_after', str),
        ('index_insert_before', str),
        ('dependency_map_replace_after', str),
        ('dependency_map_insert_before', str),
    ],
)
_ADR_ARTIFACT_SPEC = _DecisionArtifactSpec(
    metadata=ADR_METADATA_SPEC,
    index_replace_after='## Index\n',
    index_insert_before='---\n\n## Reading Order',
    dependency_map_replace_after='By ADR:\n',
    dependency_map_insert_before='[ref-1]:',
)
_DEC_ARTIFACT_SPEC = _DecisionArtifactSpec(
    metadata=DEC_METADATA_SPEC,
    index_replace_after='## Index\n',
    index_insert_before='---\n\n## Reading Order',
    dependency_map_replace_after='## Reference Map\n',
    dependency_map_insert_before='---\n\n## Maintenance Notes',
)
_ARTIFACT_SPECS = (_ADR_ARTIFACT_SPEC, _DEC_ARTIFACT_SPEC)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run decision-record derived artifact validation or synchronization."""
    root = repo_root()
    update = bool(getattr(args, 'update_derived', False))
    findings: List[str] = []
    changed_paths: List[str] = []
    for spec in _ARTIFACT_SPECS:
        records = _records(root, spec.metadata)
        family_changes, family_findings = _sync_family(root, spec, records, update=update)
        changed_paths.extend(family_changes)
        findings.extend(family_findings)
    if update and not findings:
        detail = '{} derived artifact(s) updated'.format(len(changed_paths))
        return emit_findings('Decision artifacts', [], success_detail=detail)
    return emit_findings(
        'Decision artifacts',
        findings,
        success_detail='ADR/DEC indexes and dependency maps are synchronized',
        hint='Run `di-effect docs check quality decision-artifacts --update-derived`.',
    )


def sync_decision_artifacts() -> List[Path]:
    """Synchronize all derived ADR/DEC artifacts and return changed paths."""
    root = repo_root()
    changed: List[Path] = []
    for spec in _ARTIFACT_SPECS:
        records = _records(root, spec.metadata)
        changed_paths, findings = _sync_family(root, spec, records, update=True)
        if findings:
            raise RuntimeError('\n'.join(findings))
        changed.extend(root / path for path in changed_paths)
    return changed


# ============================================================================
# Private Helpers
# ============================================================================


def _sync_family(
    root: Path,
    spec: _DecisionArtifactSpec,
    records: Sequence[_DecisionRecord],
    *,
    update: bool,
) -> Tuple[List[str], List[str]]:
    changed: List[str] = []
    findings: List[str] = []
    index_path = (
        root / spec.metadata.index_path
        if spec.metadata.index_path
        else root / spec.metadata.readme_path
    )
    map_path = (
        root / spec.metadata.dependency_map_path if spec.metadata.dependency_map_path else None
    )
    index_text = read_text(index_path, encoding='utf-8')
    next_index = _replace_or_insert_block(
        index_text,
        begin=_INDEX_BEGIN,
        end=_INDEX_END,
        replace_after=spec.index_replace_after,
        insert_before=spec.index_insert_before,
        rendered=_render_record_index(index_path, spec.metadata.prefix, records),
        path=index_path,
        findings=findings,
    )
    if next_index is not None and next_index != index_text:
        if update:
            write_text(index_path, next_index, encoding='utf-8', newline='\n')
            changed.append(_format_path(root, index_path))
        else:
            findings.append(
                '{}: generated decision index is out of date'.format(_format_path(root, index_path))
            )
    if map_path is None:
        return changed, findings
    map_text = read_text(map_path, encoding='utf-8')
    next_map = _replace_or_insert_block(
        map_text,
        begin=_MAP_BEGIN,
        end=_MAP_END,
        replace_after=spec.dependency_map_replace_after,
        insert_before=spec.dependency_map_insert_before,
        rendered=_render_dependency_map(map_path, spec.metadata.prefix, records),
        path=map_path,
        findings=findings,
    )
    if next_map is not None and next_map != map_text:
        if update:
            write_text(map_path, next_map, encoding='utf-8', newline='\n')
            changed.append(_format_path(root, map_path))
        else:
            findings.append(
                '{}: generated dependency map is out of date'.format(_format_path(root, map_path))
            )
    return changed, findings


def _records(root: Path, spec: DecisionRecordMetadataSpec) -> List[_DecisionRecord]:
    records = [_parse_record(path) for path in _primary_files(root, spec)]
    return sorted(records, key=lambda item: item.record_id)


def _primary_files(root: Path, spec: DecisionRecordMetadataSpec) -> List[Path]:
    files = list((root / spec.accepted_root).glob('{}-*.md'.format(spec.prefix.lower())))
    files.extend((root / spec.archive_root).glob('{}-*.md'.format(spec.prefix.lower())))
    return sorted(path for path in files if path.is_file())


def _parse_record(path: Path) -> _DecisionRecord:
    text = read_text(path, encoding='utf-8')
    heading = _HEADING_RE.search(text)
    if heading is None:
        message = '{}: missing decision-record heading'.format(path.as_posix())
        raise RuntimeError(message)
    frontmatter = decision_frontmatter_fields(text)
    return _DecisionRecord(
        record_id=heading.group('id'),
        title=heading.group('title'),
        status=_normalize_status(frontmatter.get('status', '')),
        decision_version=frontmatter.get('decision_version', ''),
        decision_changed=frontmatter.get('decision_changed', ''),
        record_reviewed=frontmatter.get('record_reviewed', ''),
        path=path,
        text=text,
    )


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]


def _replace_or_insert_block(
    text: str,
    *,
    begin: str,
    end: str,
    replace_after: str,
    insert_before: str,
    rendered: str,
    path: Path,
    findings: List[str],
) -> Optional[str]:
    block = '{}\n\n{}\n\n{}'.format(begin, rendered.rstrip(), end)
    if begin in text or end in text:
        if begin not in text or end not in text:
            findings.append('{}: generated block markers are incomplete'.format(path.as_posix()))
            return None
        prefix, remainder = text.split(begin, 1)
        _old, suffix = remainder.split(end, 1)
        return _join_bounded_block(prefix, block, suffix)
    if replace_after in text and insert_before in text:
        prefix, remainder = text.split(replace_after, 1)
        _old, suffix = remainder.split(insert_before, 1)
        return '{}{}\n\n{}\n\n{}{}'.format(
            prefix,
            replace_after.rstrip(),
            block,
            insert_before,
            suffix,
        )
    if insert_before not in text:
        findings.append(
            '{}: cannot place generated block before {}'.format(path.as_posix(), insert_before)
        )
        return None
    prefix, suffix = text.split(insert_before, 1)
    return '{}\n\n{}\n\n{}{}'.format(prefix.rstrip(), block, insert_before, suffix)


def _join_bounded_block(prefix: str, block: str, suffix: str) -> str:
    return '{}\n\n{}\n\n{}'.format(prefix.rstrip(), block, suffix.lstrip('\n'))


def _render_record_index(
    index_path: Path,
    prefix: str,
    records: Sequence[_DecisionRecord],
) -> str:
    accepted = [record for record in records if record.status == 'Accepted']
    superseded = [record for record in records if record.status == 'Superseded']
    lines = [
        '### Accepted',
        '',
    ]
    lines.extend(
        _markdown_table(
            [prefix, 'Title', 'Version', 'Changed', 'Reviewed'],
            [_index_cells(index_path, record) for record in accepted],
        )
    )
    lines.extend(
        [
            '',
            '### Superseded',
            '',
        ]
    )
    lines.extend(
        _markdown_table(
            [prefix, 'Title', 'Version', 'Changed', 'Reviewed'],
            [_index_cells(index_path, record) for record in superseded],
        )
    )
    return '\n'.join(lines)


def _index_cells(index_path: Path, record: _DecisionRecord) -> List[str]:
    return [
        _record_link(index_path, record),
        _escape_cell(record.title),
        record.decision_version,
        record.decision_changed,
        record.record_reviewed,
    ]


def _render_dependency_map(
    map_path: Path,
    prefix: str,
    records: Sequence[_DecisionRecord],
) -> str:
    rows = []
    record_ids = {record.record_id for record in records}
    record_id_re = _record_id_re(prefix)
    for record in records:
        references = [
            reference
            for reference in _references(record.text, record_id_re)
            if reference != record.record_id and reference in record_ids
        ]
        rows.append(
            [
                _record_link(map_path, record),
                ', '.join(references) if references else _NO_REFERENCES,
            ]
        )
    return '\n'.join(_markdown_table([prefix, 'References ({} IDs)'.format(prefix)], rows))


def _markdown_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    all_rows = [list(headers), *[list(row) for row in rows]]
    widths = [
        max(_MIN_TABLE_COLUMN_WIDTH, *(len(row[index]) for row in all_rows))
        for index in range(len(headers))
    ]
    lines = [
        _markdown_table_row(headers, widths),
        _markdown_table_row(['-' * width for width in widths], widths),
    ]
    for row in rows:
        lines.append(_markdown_table_row(row, widths))
    return lines


def _markdown_table_row(cells: Sequence[str], widths: Sequence[int]) -> str:
    padded = [str(cell).ljust(widths[index]) for index, cell in enumerate(cells)]
    return '| {} |'.format(' | '.join(padded))


def _references(text: str, record_id_re: Pattern[str]) -> List[str]:
    seen = set()
    references = []
    for match in record_id_re.finditer(text):
        record_id = '{}-{}'.format(match.group(1).upper(), match.group(2))
        if record_id in seen:
            continue
        seen.add(record_id)
        references.append(record_id)
    return sorted(references)


def _record_link(from_path: Path, record: _DecisionRecord) -> str:
    target = os.path.relpath(record.path, from_path.parent).replace(os.sep, '/')
    return '[{}]({})'.format(record.record_id, target)


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(r'\b({})-(\d{{3}})\b'.format(prefix), re.IGNORECASE)


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
