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
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.quality.decisions._frontmatter_schema import decision_frontmatter_fields
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DECISION_GRAPH_PATH
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphRecord
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import planned_graph_update
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DECISION_RECORD_MANIFEST_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DecisionManifestRecord,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    planned_manifest_update,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families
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
_SUMMARY_BEGIN = '<!-- decision-family-summary:begin -->'
_SUMMARY_END = '<!-- decision-family-summary:end -->'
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
        ('supersedes', str),
        ('superseded_by', str),
    ],
)
_DecisionArtifactUpdate = NamedTuple(
    '_DecisionArtifactUpdate',
    [
        ('path', Path),
        ('before', str),
        ('after', str),
    ],
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run decision-record derived artifact validation or synchronization."""
    root = repo_root()
    update = bool(getattr(args, 'update_derived', False))
    artifact_updates, findings = plan_decision_artifact_updates()
    if not update:
        findings.extend(_planned_update_findings(root, artifact_updates))
    if update and not findings:
        apply_decision_artifact_updates(artifact_updates)
        detail = '{} derived artifact(s) updated; {}'.format(
            len(artifact_updates),
            _artifact_precheck_summary(root, artifact_updates),
        )
        return emit_findings('Decision artifacts', [], success_detail=detail)
    return emit_findings(
        'Decision artifacts',
        findings,
        success_detail='{}; ADR/DEC indexes and dependency maps are synchronized'.format(
            _artifact_precheck_summary(root, artifact_updates)
        ),
        hint='Run `di-effect docs check quality decision-artifacts --update-derived`.',
    )


def sync_decision_artifacts() -> List[Path]:
    """Synchronize all derived ADR/DEC artifacts and return changed paths."""
    artifact_updates, findings = plan_decision_artifact_updates()
    if findings:
        raise RuntimeError('\n'.join(findings))
    apply_decision_artifact_updates(artifact_updates)
    return [update.path for update in artifact_updates]


def plan_decision_artifact_updates(
    record_overrides: Optional[Dict[Path, str]] = None,
    *,
    root: Optional[Path] = None,
) -> Tuple[List[_DecisionArtifactUpdate], List[str]]:
    """Return derived decision artifact writes without mutating the filesystem."""
    root = repo_root() if root is None else root
    updates: List[_DecisionArtifactUpdate] = []
    findings: List[str] = []
    all_records: List[_DecisionRecord] = []
    families = decision_record_families(root)
    for spec in families:
        records = _records(root, spec.metadata, record_overrides=record_overrides)
        all_records.extend(records)
        family_updates, family_findings = _planned_family_updates(root, spec, records)
        updates.extend(family_updates)
        findings.extend(family_findings)
    graph_update, graph_findings = planned_graph_update(
        root, [_graph_record(record) for record in all_records]
    )
    if graph_update is not None:
        updates.append(
            _DecisionArtifactUpdate(
                path=graph_update.path,
                before=graph_update.before,
                after=graph_update.after,
            )
        )
    findings.extend(graph_findings)
    manifest_update = planned_manifest_update(
        root,
        families,
        [_manifest_record(record) for record in all_records],
    )
    if manifest_update.after != manifest_update.before:
        updates.append(
            _DecisionArtifactUpdate(
                path=manifest_update.path,
                before=manifest_update.before,
                after=manifest_update.after,
            )
        )
    return updates, findings


def decision_graph_records(
    *,
    root: Optional[Path] = None,
    record_overrides: Optional[Dict[Path, str]] = None,
) -> List[DecisionGraphRecord]:
    """Return decision records in the generated graph shape without rendering artifacts."""
    active_root = repo_root() if root is None else root
    records: List[_DecisionRecord] = []
    for spec in decision_record_families(active_root):
        records.extend(_records(active_root, spec.metadata, record_overrides=record_overrides))
    return [_graph_record(record) for record in sorted(records, key=lambda item: item.record_id)]


def apply_decision_artifact_updates(updates: Sequence[_DecisionArtifactUpdate]) -> None:
    """Apply precomputed derived artifact writes."""
    for update in updates:
        if update.after != update.before:
            update.path.parent.mkdir(parents=True, exist_ok=True)
            write_text(update.path, update.after, encoding='utf-8', newline='\n')


# ============================================================================
# Private Helpers
# ============================================================================


def _planned_family_updates(
    root: Path,
    spec: DecisionRecordFamilySpec,
    records: Sequence[_DecisionRecord],
) -> Tuple[List[_DecisionArtifactUpdate], List[str]]:
    updates: List[_DecisionArtifactUpdate] = []
    findings: List[str] = []
    readme_path = root / spec.metadata.readme_path
    readme_text = read_text(readme_path, encoding='utf-8')
    next_readme = _replace_or_insert_block(
        readme_text,
        begin=_SUMMARY_BEGIN,
        end=_SUMMARY_END,
        replace_after='## Canonical Index',
        insert_before='---',
        rendered=_render_family_summary(root, readme_path, spec, records),
        path=readme_path,
        findings=findings,
    )
    if next_readme is not None and next_readme != readme_text:
        updates.append(
            _DecisionArtifactUpdate(path=readme_path, before=readme_text, after=next_readme)
        )
    index_path = (
        root / spec.metadata.index_path
        if spec.metadata.index_path
        else root / spec.metadata.readme_path
    )
    map_path = (
        root / spec.metadata.dependency_map_path if spec.metadata.dependency_map_path else None
    )
    index_text = read_text(index_path, encoding='utf-8')
    findings.extend(_artifact_boundary_findings(root, spec, index_path, index_text))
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
        updates.append(
            _DecisionArtifactUpdate(path=index_path, before=index_text, after=next_index)
        )
    if map_path is None:
        return updates, findings
    map_text = read_text(map_path, encoding='utf-8')
    findings.extend(_artifact_boundary_findings(root, spec, map_path, map_text))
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
        updates.append(_DecisionArtifactUpdate(path=map_path, before=map_text, after=next_map))
    return updates, findings


def _planned_update_findings(
    root: Path,
    updates: Sequence[_DecisionArtifactUpdate],
) -> List[str]:
    findings: List[str] = []
    for update in updates:
        rel = _format_path(root, update.path)
        if update.path.name.endswith('-index.md'):
            findings.append('{}: generated decision index is out of date'.format(rel))
        elif update.path.name.endswith('-dependency-map.md'):
            findings.append('{}: generated dependency map is out of date'.format(rel))
        elif update.path == root / DECISION_GRAPH_PATH:
            findings.append('{}: generated decision graph is out of date'.format(rel))
        elif update.path == root / DECISION_RECORD_MANIFEST_PATH:
            findings.append('{}: generated decision manifest is out of date'.format(rel))
        elif update.path.name == 'README.md':
            findings.append('{}: generated decision family summary is out of date'.format(rel))
        else:
            findings.append('{}: generated decision artifact is out of date'.format(rel))
    return findings


def _artifact_precheck_summary(
    root: Path,
    updates: Sequence[_DecisionArtifactUpdate],
) -> str:
    if not updates:
        return 'precheck: no artifact drift'
    counts: Dict[str, int] = {}
    for update in updates:
        kind = _artifact_kind(root, update.path)
        counts[kind] = counts.get(kind, 0) + 1
    return 'precheck: {}'.format(
        ', '.join('{}={}'.format(key, counts[key]) for key in sorted(counts))
    )


def _artifact_kind(root: Path, path: Path) -> str:
    if path.name == 'README.md':
        return 'family-summary'
    if path.name.endswith('-index.md'):
        return 'index'
    if path.name.endswith('-dependency-map.md'):
        return 'dependency-map'
    if path == root / DECISION_GRAPH_PATH:
        return 'graph'
    if path == root / DECISION_RECORD_MANIFEST_PATH:
        return 'manifest'
    return 'other'


def _artifact_boundary_findings(
    root: Path,
    spec: DecisionRecordFamilySpec,
    path: Path,
    text: str,
) -> List[str]:
    rel = _format_path(root, path)
    readme_text = read_text(root / spec.metadata.readme_path, encoding='utf-8')
    findings: List[str] = []
    if _INDEX_BEGIN in readme_text or _MAP_BEGIN in readme_text:
        findings.append(
            '{}: README must remain a landing guide, not a generated decision artifact'.format(
                _format_path(root, root / spec.metadata.readme_path)
            )
        )
    if spec.metadata.index_path and path == root / spec.metadata.index_path:
        if (_INDEX_BEGIN in text) != (_INDEX_END in text):
            findings.append('{}: decision index generated markers are incomplete'.format(rel))
        if _MAP_BEGIN in text:
            findings.append(
                '{}: decision index must not contain dependency-map markers'.format(rel)
            )
    if spec.metadata.dependency_map_path and path == root / spec.metadata.dependency_map_path:
        if (_MAP_BEGIN in text) != (_MAP_END in text):
            findings.append('{}: dependency-map generated markers are incomplete'.format(rel))
        if _INDEX_BEGIN in text:
            findings.append('{}: dependency map must not contain index markers'.format(rel))
    return findings


def _render_family_summary(
    root: Path,
    readme_path: Path,
    spec: DecisionRecordFamilySpec,
    records: Sequence[_DecisionRecord],
) -> str:
    accepted_count = len([record for record in records if record.status == 'Accepted'])
    superseded_count = len([record for record in records if record.status == 'Superseded'])
    latest_change = max((record.decision_changed for record in records), default='-')
    prefix = spec.metadata.prefix
    index_path = spec.metadata.index_path or spec.metadata.readme_path
    rows = [
        [
            '{} Index'.format(prefix),
            _path_link(readme_path, root / index_path),
            'Generated record table; accepted={}, superseded={}, latest_change={}.'.format(
                accepted_count,
                superseded_count,
                latest_change,
            ),
        ],
        [
            '{} Implementation Links'.format(prefix),
            _path_link(readme_path, root / spec.metadata.code_links_path),
            'Authored forward implementation links plus generated reverse lookup.',
        ],
        [
            'Decision Knowledge Graph',
            _path_link(readme_path, root / DECISION_GRAPH_PATH),
            'Generated cross-family edge audit for ADR and DEC records.',
        ],
        [
            'Decision Record Manifest',
            _path_link(readme_path, root / DECISION_RECORD_MANIFEST_PATH),
            'Generated machine-readable ADR/DEC family and record projection.',
        ],
    ]
    if spec.metadata.dependency_map_path is not None:
        rows.insert(
            1,
            [
                '{} Dependency Map'.format(prefix),
                _path_link(readme_path, root / spec.metadata.dependency_map_path),
                'Generated decision-reference rows for every primary {} record.'.format(prefix),
            ],
        )
    return '\n'.join(_markdown_table(['Artifact', 'Path', 'Role'], rows))


def _records(
    root: Path,
    spec: DecisionRecordMetadataSpec,
    *,
    record_overrides: Optional[Dict[Path, str]] = None,
) -> List[_DecisionRecord]:
    overrides = record_overrides or {}
    records = [
        _parse_record(path, text=overrides.get(path.resolve()) or overrides.get(path))
        for path in _primary_files(root, spec)
    ]
    return sorted(records, key=lambda item: item.record_id)


def _primary_files(root: Path, spec: DecisionRecordMetadataSpec) -> List[Path]:
    files = list((root / spec.accepted_root).glob('{}-*.md'.format(spec.prefix.lower())))
    files.extend((root / spec.archive_root).glob('{}-*.md'.format(spec.prefix.lower())))
    return sorted(path for path in files if path.is_file())


def _parse_record(path: Path, *, text: Optional[str] = None) -> _DecisionRecord:
    record_text = text if text is not None else read_text(path, encoding='utf-8')
    heading = _HEADING_RE.search(record_text)
    if heading is None:
        message = '{}: missing decision-record heading'.format(path.as_posix())
        raise RuntimeError(message)
    frontmatter = decision_frontmatter_fields(record_text)
    return _DecisionRecord(
        record_id=heading.group('id'),
        title=heading.group('title'),
        status=_normalize_status(frontmatter.get('status', '')),
        decision_version=frontmatter.get('decision_version', ''),
        decision_changed=frontmatter.get('decision_changed', ''),
        record_reviewed=frontmatter.get('record_reviewed', ''),
        path=path,
        text=record_text,
        supersedes=frontmatter.get('supersedes', ''),
        superseded_by=frontmatter.get('superseded_by', ''),
    )


def _graph_record(record: _DecisionRecord) -> DecisionGraphRecord:
    return DecisionGraphRecord(
        record_id=record.record_id,
        status=record.status,
        decision_changed=record.decision_changed,
        path=record.path,
        text=record.text,
        supersedes=record.supersedes,
        superseded_by=record.superseded_by,
    )


def _manifest_record(record: _DecisionRecord) -> DecisionManifestRecord:
    return DecisionManifestRecord(
        record_id=record.record_id,
        title=record.title,
        status=record.status,
        decision_version=record.decision_version,
        decision_changed=record.decision_changed,
        record_reviewed=record.record_reviewed,
        path=record.path,
        text=record.text,
        supersedes=record.supersedes,
        superseded_by=record.superseded_by,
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


def _list_or_dash(items: Sequence[str]) -> str:
    return ', '.join(items) if items else _NO_REFERENCES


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


def _path_link(from_path: Path, target_path: Path) -> str:
    target = os.path.relpath(target_path, from_path.parent).replace(os.sep, '/')
    return '[{}]({})'.format(target_path.name, target)


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(r'\b({})-(\d{{3}})\b'.format(prefix), re.IGNORECASE)


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
