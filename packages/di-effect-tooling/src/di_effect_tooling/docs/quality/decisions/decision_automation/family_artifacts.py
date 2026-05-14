"""Decision-family index and dependency-map rendering.

Responsibility: render generated ADR/DEC family summaries, indexes, and dependency maps.
Usage: imported by decision artifact planning.
Boundary: family-scoped Markdown projections only; graph, manifest, and changelog render elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.decisions.decision_automation.changelog import (
    DECISION_CHANGELOG_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DECISION_GRAPH_PATH
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DECISION_RECORD_MANIFEST_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.models import (
    DecisionArtifactUpdate,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.models import DecisionRecord
from di_effect_tooling.docs.quality.decisions.decision_automation.projections.coverage import (
    DECISION_COVERAGE_MATRIX_PATH,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown_with_runtime_fallback
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_path

# ============================================================================
# Types and Constants
# ============================================================================

_INDEX_BEGIN = '<!-- decision-record-index:begin -->'
_INDEX_END = '<!-- decision-record-index:end -->'
_MAP_BEGIN = '<!-- decision-dependency-map:begin -->'
_MAP_END = '<!-- decision-dependency-map:end -->'
_SUMMARY_BEGIN = '<!-- decision-family-summary:begin -->'
_SUMMARY_END = '<!-- decision-family-summary:end -->'
_NO_REFERENCES = '-'
_MIN_TABLE_COLUMN_WIDTH = 3
_LINK_LABEL_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')

# ============================================================================
# Public API
# ============================================================================


def planned_family_updates(
    root: Path,
    spec: DecisionRecordFamilySpec,
    records: Sequence[DecisionRecord],
) -> Tuple[List[DecisionArtifactUpdate], List[str]]:
    """Return generated family artifact writes without mutating the filesystem."""
    updates: List[DecisionArtifactUpdate] = []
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
    if next_readme is not None:
        next_readme = _format_markdown(root, readme_path, next_readme)
    if next_readme is not None and next_readme != readme_text:
        updates.append(
            DecisionArtifactUpdate(path=readme_path, before=readme_text, after=next_readme)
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
        rendered=_render_record_index(index_path, spec.metadata, records),
        path=index_path,
        findings=findings,
    )
    if next_index is not None:
        next_index = _format_markdown(root, index_path, next_index)
    if next_index is not None and next_index != index_text:
        updates.append(DecisionArtifactUpdate(path=index_path, before=index_text, after=next_index))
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
        rendered=_render_dependency_map(map_path, spec.metadata, records),
        path=map_path,
        findings=findings,
    )
    if next_map is not None:
        next_map = _format_markdown(root, map_path, next_map)
    if next_map is not None and next_map != map_text:
        updates.append(DecisionArtifactUpdate(path=map_path, before=map_text, after=next_map))
    return updates, findings


# ============================================================================
# Private Helpers
# ============================================================================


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
            f'{_format_path(root, root / spec.metadata.readme_path)}: README must remain a landing guide, not a generated decision artifact'
        )
    if spec.metadata.index_path and path == root / spec.metadata.index_path:
        if (_INDEX_BEGIN in text) != (_INDEX_END in text):
            findings.append(f'{rel}: decision index generated markers are incomplete')
        if _MAP_BEGIN in text:
            findings.append(f'{rel}: decision index must not contain dependency-map markers')
    if spec.metadata.dependency_map_path and path == root / spec.metadata.dependency_map_path:
        if (_MAP_BEGIN in text) != (_MAP_END in text):
            findings.append(f'{rel}: dependency-map generated markers are incomplete')
        if _INDEX_BEGIN in text:
            findings.append(f'{rel}: dependency map must not contain index markers')
    return findings


def _render_family_summary(
    root: Path,
    readme_path: Path,
    spec: DecisionRecordFamilySpec,
    records: Sequence[DecisionRecord],
) -> str:
    accepted_count = len([record for record in records if record.status == 'Accepted'])
    superseded_count = len([record for record in records if record.status == 'Superseded'])
    latest_change = max((record.decision_changed for record in records), default='-')
    prefix = spec.metadata.prefix
    index_path = spec.metadata.index_path or spec.metadata.readme_path
    rows = [
        [
            f'{prefix} Index',
            _path_link(readme_path, root / index_path),
            '{}; accepted={}, superseded={}, latest_change={}.'.format(
                spec.metadata.authority_surface,
                accepted_count,
                superseded_count,
                latest_change,
            ),
        ],
        [
            f'{prefix} Implementation Links',
            _path_link(readme_path, root / spec.metadata.code_links_path),
            'Authored forward implementation links plus generated reverse lookup.',
        ],
        [
            'Decision Knowledge Graph',
            _path_link(readme_path, root / DECISION_GRAPH_PATH),
            'Generated cross-family edge audit for ADR and DEC records.',
        ],
        [
            'Decision Changelog',
            _path_link(readme_path, root / DECISION_CHANGELOG_PATH),
            'Generated cross-family ledger event stream with impact text.',
        ],
        [
            'Decision Coverage Matrix',
            _path_link(readme_path, root / DECISION_COVERAGE_MATRIX_PATH),
            'Generated typed evidence, impact-category, and graph coverage matrix.',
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
                f'{prefix} Dependency Map',
                _path_link(readme_path, root / spec.metadata.dependency_map_path),
                f'Generated decision-reference rows for every primary {prefix} record.',
            ],
        )
    return '\n'.join(_markdown_table(['Artifact', 'Path', 'Role'], rows))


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
    block = f'{begin}\n\n{rendered.rstrip()}\n\n{end}'
    if begin in text or end in text:
        if begin not in text or end not in text:
            findings.append(f'{path.as_posix()}: generated block markers are incomplete')
            return None
        prefix, remainder = text.split(begin, 1)
        _old, suffix = remainder.split(end, 1)
        return _join_bounded_block(prefix, block, suffix)
    if replace_after in text and insert_before in text:
        prefix, remainder = text.split(replace_after, 1)
        _old, suffix = remainder.split(insert_before, 1)
        return f'{prefix}{replace_after.rstrip()}\n\n{block}\n\n{insert_before}{suffix}'
    if insert_before not in text:
        findings.append(f'{path.as_posix()}: cannot place generated block before {insert_before}')
        return None
    prefix, suffix = text.split(insert_before, 1)
    return f'{prefix.rstrip()}\n\n{block}\n\n{insert_before}{suffix}'


def _format_markdown(root: Path, path: Path, text: str) -> str:
    config_path = resolve_mdformat_config_path(root)
    return format_strict_markdown_with_runtime_fallback(
        path,
        text,
        config_dir=config_path.parent if config_path is not None else None,
        config_path=config_path,
    )


def _join_bounded_block(prefix: str, block: str, suffix: str) -> str:
    return '{}\n\n{}\n\n{}'.format(prefix.rstrip(), block, suffix.lstrip('\n'))


def _render_record_index(
    index_path: Path,
    spec: DecisionRecordMetadataSpec,
    records: Sequence[DecisionRecord],
) -> str:
    prefix = spec.prefix
    accepted = [record for record in records if record.status == 'Accepted']
    superseded = [record for record in records if record.status == 'Superseded']
    lines = [
        '### Accepted',
        '',
    ]
    lines.extend(
        _markdown_table(
            [prefix, 'Title', 'Authority', 'Version', 'Changed', 'Reviewed'],
            [_index_cells(index_path, spec, record) for record in accepted],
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
            [prefix, 'Title', 'Authority', 'Version', 'Changed', 'Reviewed'],
            [_index_cells(index_path, spec, record) for record in superseded],
        )
    )
    return '\n'.join(lines)


def _index_cells(
    index_path: Path,
    spec: DecisionRecordMetadataSpec,
    record: DecisionRecord,
) -> List[str]:
    return [
        _record_link(index_path, record),
        _escape_cell(record.title),
        _escape_cell(spec.authority_surface),
        record.decision_version,
        record.decision_changed,
        record.record_reviewed,
    ]


def _render_dependency_map(
    map_path: Path,
    spec: DecisionRecordMetadataSpec,
    records: Sequence[DecisionRecord],
) -> str:
    rows = []
    prefix = spec.prefix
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
                _list_or_dash(references),
                _dependency_impact(spec, record, references),
            ]
        )
    return '\n'.join(_markdown_table([prefix, f'References ({prefix} IDs)', 'Impact'], rows))


def _dependency_impact(
    spec: DecisionRecordMetadataSpec,
    record: DecisionRecord,
    references: Sequence[str],
) -> str:
    scope = _plain_cell_text(record.scope or spec.authority_boundary)
    if references:
        return '{} coordinates {} with {}.'.format(
            spec.authority_surface,
            _escape_cell(scope).rstrip('.'),
            ', '.join(references),
        )
    return '{} owns {} without same-family dependency.'.format(
        spec.authority_surface,
        _escape_cell(scope).rstrip('.'),
    )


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
        record_id = f'{match.group(1).upper()}-{match.group(2)}'
        if record_id in seen:
            continue
        seen.add(record_id)
        references.append(record_id)
    return sorted(references)


def _record_link(from_path: Path, record: DecisionRecord) -> str:
    target = os.path.relpath(record.path, from_path.parent).replace(os.sep, '/')
    return f'[{record.record_id}]({target})'


def _path_link(from_path: Path, target_path: Path) -> str:
    target = os.path.relpath(target_path, from_path.parent).replace(os.sep, '/')
    return f'[{target_path.name}]({target})'


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(rf'\b({prefix})-(\d{{3}})\b', re.IGNORECASE)


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _plain_cell_text(value: str) -> str:
    token = _LINK_LABEL_RE.sub(r'\1', str(value or ''))
    return _escape_cell(token.replace('`', ''))


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
