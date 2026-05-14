"""Documentation auto-block freshness rendering."""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import date
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Public API
# ============================================================================


def render_doc_freshness_audit(root: Path, policy: dict) -> str:
    """Render the doc freshness audit payload."""
    classes = _load_doc_classes(policy)
    rows = []
    for path in _collect_class_docs(root, classes):
        doc_class = _match_doc_class(path, classes, root)
        if doc_class is None:
            continue
        metadata = _read_metadata(path, doc_class.metadata_field)
        if metadata is None:
            if doc_class.metadata_required:
                rows.append(_row(root, path, doc_class, 'missing', None, 'missing metadata'))
            continue
        age = (utc_today() - metadata).days
        if age > doc_class.max_age_days:
            rows.append(_row(root, path, doc_class, metadata.isoformat(), age, 'stale age'))
    governed = len(_collect_class_docs(root, classes))
    missing = sum(1 for row in rows if row['issue'] == 'missing metadata')
    stale = sum(1 for row in rows if row['issue'] == 'stale age')
    lines = [
        f'- Governed docs: {governed}',
        f'- Stale (age): {stale}',
        f'- Missing metadata: {missing}',
    ]
    lines.extend(_render_freshness_table(rows[:50]))
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DocClass:
    name: str
    patterns: Tuple[str, ...]
    max_age_days: int
    metadata_field: str
    metadata_required: bool


def _load_doc_classes(policy: dict) -> Tuple[_DocClass, ...]:
    raw = policy.get('doc_classes', {}) if isinstance(policy, dict) else {}
    classes: List[_DocClass] = []
    if not isinstance(raw, dict):
        return ()
    for name, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        patterns = tuple(str(item) for item in entry.get('patterns', ()) if item)
        if not patterns:
            continue
        classes.append(
            _DocClass(
                name=str(name),
                patterns=patterns,
                max_age_days=int(entry.get('max_age_days', 0) or 0),
                metadata_field=str(entry.get('metadata_field', 'Last Updated')),
                metadata_required=bool(entry.get('metadata_required', True)),
            )
        )
    return tuple(classes)


def _collect_class_docs(root: Path, classes: Sequence[_DocClass]) -> List[Path]:
    found = []
    seen = set()
    patterns = tuple(pattern for doc_class in classes for pattern in doc_class.patterns)
    if not patterns:
        return []
    for path in iter_repo_paths_by_suffix(root, suffixes=('.md',)):
        rel = path.relative_to(root).as_posix()
        if matches_any_path_glob(rel, patterns) and path not in seen:
            seen.add(path)
            found.append(path)
    return sorted(found, key=lambda item: item.relative_to(root).as_posix())


def _match_doc_class(path: Path, classes: Sequence[_DocClass], root: Path) -> Optional[_DocClass]:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    for doc_class in classes:
        if matches_any_path_glob(rel, doc_class.patterns):
            return doc_class
    return None


def _read_metadata(path: Path, field: str) -> Optional[date]:
    pattern = re.compile(rf'^- \*\*{re.escape(field)}\*\*:\s*(\d{{4}}-\d{{2}}-\d{{2}})\s*$')
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return None
    for line in lines:
        match = pattern.match(line.strip())
        if match:
            try:
                return date_fromisoformat(match.group(1))
            except ValueError:
                return None
    return None


def _row(
    root: Path, path: Path, doc_class: _DocClass, last_updated: str, age: Optional[int], issue: str
) -> Dict[str, object]:
    return {
        'path': path.relative_to(root).as_posix(),
        'class': doc_class.name,
        'last_updated': last_updated,
        'age': age,
        'issue': issue,
    }


def _render_freshness_table(rows: Sequence[Dict[str, object]]) -> List[str]:
    if not rows:
        return []
    headers = ('Path', 'Class', 'Last Updated', 'Age (days)', 'Issue')
    body = [
        (
            _escape_markdown_table_cell(str(row.get('path', ''))),
            _escape_markdown_table_cell(str(row.get('class', ''))),
            _escape_markdown_table_cell(str(row.get('last_updated', ''))),
            '' if row.get('age') is None else _escape_markdown_table_cell(str(row.get('age'))),
            _escape_markdown_table_cell(str(row.get('issue', ''))),
        )
        for row in rows
    ]
    widths = [len(item) for item in headers]
    for row in body:
        widths = [max(width, len(value)) for width, value in zip(widths, row)]
    lines = ['']
    lines.append(_format_row(headers, widths))
    lines.append(_format_row(tuple('-' * width for width in widths), widths))
    lines.extend(_format_row(row, widths) for row in body)
    return lines


def _format_row(values: Sequence[str], widths: Sequence[int]) -> str:
    return '| ' + ' | '.join(value.ljust(width) for value, width in zip(values, widths)) + ' |'


def _escape_markdown_table_cell(value: str) -> str:
    return value.replace('_', r'\_')
