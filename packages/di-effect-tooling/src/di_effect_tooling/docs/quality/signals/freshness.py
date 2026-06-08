"""Documentation freshness check runtime."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.runtime.time import utc_today
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths
from di_effect_tooling.docs.reporting import build_docs_report_payload
from di_effect_tooling.docs.runtime.changed import collect_changed_markdown_targets
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_GOVERNANCE = Path('.config/tooling/docs/governance.toml')
DEFAULT_CHANGED_ONLY = True
ARCHIVE_CANDIDATES_REPORT = 'var/reports/docs/archive-candidates.json'
CHECK_TITLE = 'Document freshness'

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    root = repo_root()
    policy = _load_governance_policy(root, getattr(args, 'governance_config', DEFAULT_GOVERNANCE))
    classes = _load_doc_classes(policy)
    paths = _selected_freshness_paths(root, args, classes)
    if not paths:
        emit_check_skip(CHECK_TITLE, reason='no markdown files selected')
        return 0
    rows = _collect_freshness_rows(root, paths, classes)
    if bool(getattr(args, 'propose_archive', False)):
        _write_archive_candidates_report(root, rows, selected_count=len(paths))
    return emit_findings(
        CHECK_TITLE,
        [_format_freshness_issue(row) for row in rows],
        success_detail=f'{len(paths)} markdown file(s) scanned',
        hint='Update active docs, adjust metadata, or archive/supersede stale historical surfaces.',
    )


def collect_freshness_report_rows(
    root: Path,
    *,
    governance_config: Path | None = None,
) -> list[dict[str, object]]:
    """Return full-scope freshness findings as JSON-compatible report rows."""
    policy = _load_governance_policy(root, governance_config or DEFAULT_GOVERNANCE)
    classes = _load_doc_classes(policy)
    paths = _collect_class_docs(root, classes)
    return [row.as_report_row() for row in _collect_freshness_rows(root, paths, classes)]


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DocClass:
    """Configured freshness class."""

    name: str
    patterns: tuple[str, ...]
    max_age_days: int
    metadata_field: str
    metadata_required: bool


@frozen
class _FreshnessRow:
    """One document freshness finding."""

    path: str
    doc_class: str
    metadata_field: str
    last_updated: str
    age_days: int | None
    max_age_days: int
    issue: str

    def as_report_row(self) -> dict[str, object]:
        """Return a JSON-compatible report row."""
        return {
            'path': self.path,
            'class': self.doc_class,
            'metadata_field': self.metadata_field,
            'last_updated': self.last_updated,
            'age_days': self.age_days,
            'max_age_days': self.max_age_days,
            'issue': self.issue,
        }


def _load_governance_policy(root: Path, value: object) -> dict:
    """Load the docs governance policy."""
    path = Path(str(value or DEFAULT_GOVERNANCE))
    if not path.is_absolute():
        path = root / path
    return load_toml_mapping(path, encoding='utf-8')


def _load_doc_classes(policy: dict) -> tuple[_DocClass, ...]:
    """Return configured document freshness classes."""
    raw = policy.get('doc_classes', {}) if isinstance(policy, dict) else {}
    if not isinstance(raw, dict):
        return ()
    classes: list[_DocClass] = []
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


def _selected_freshness_paths(root: Path, args: object, classes: Sequence[_DocClass]) -> list[Path]:
    """Return the freshness scan scope for one CLI invocation."""
    raw_paths = getattr(args, 'paths', None)
    if raw_paths:
        return selected_markdown_paths(
            raw_paths, root=root, path_glob_matcher=matches_any_path_glob
        )
    if bool(getattr(args, 'changed_only', DEFAULT_CHANGED_ONLY)):
        return _changed_freshness_paths(root, args, classes)
    return _collect_class_docs(root, classes)


def _collect_class_docs(root: Path, classes: Sequence[_DocClass]) -> list[Path]:
    """Return all Markdown docs selected by configured freshness classes."""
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


def _collect_freshness_rows(
    root: Path,
    paths: Sequence[Path],
    classes: Sequence[_DocClass],
) -> list[_FreshnessRow]:
    """Return freshness findings for selected docs."""
    rows: list[_FreshnessRow] = []
    for path in sorted(paths, key=lambda item: _format_rel(root, item)):
        rel = _format_rel(root, path)
        if _is_historical_doc(path, root):
            continue
        doc_class = _match_doc_class(path, classes, root)
        if doc_class is None:
            continue
        metadata = _read_metadata_date(path, doc_class.metadata_field)
        if metadata is None:
            if doc_class.metadata_required:
                rows.append(
                    _FreshnessRow(
                        path=rel,
                        doc_class=doc_class.name,
                        metadata_field=doc_class.metadata_field,
                        last_updated='missing',
                        age_days=None,
                        max_age_days=doc_class.max_age_days,
                        issue='missing metadata',
                    )
                )
            continue
        age = (utc_today() - metadata).days
        if age > doc_class.max_age_days:
            rows.append(
                _FreshnessRow(
                    path=rel,
                    doc_class=doc_class.name,
                    metadata_field=doc_class.metadata_field,
                    last_updated=metadata.isoformat(),
                    age_days=age,
                    max_age_days=doc_class.max_age_days,
                    issue='stale age',
                )
            )
    return rows


def _is_historical_doc(path: Path, root: Path) -> bool:
    """Return whether one doc is outside active freshness governance."""
    rel = _format_rel(root, path)
    if 'archive' in Path(rel).parts:
        return True
    status = _read_metadata_value(path, 'Status')
    return status.casefold() in {'archived', 'superseded', 'deprecated'}


def _match_doc_class(path: Path, classes: Sequence[_DocClass], root: Path) -> _DocClass | None:
    """Return the most specific configured class matching one path."""
    rel = _format_rel(root, path)
    matched: list[tuple[int, _DocClass]] = []
    for doc_class in classes:
        score = _matching_doc_class_score(rel, doc_class)
        if score >= 0:
            matched.append((score, doc_class))
    if not matched:
        return None
    return max(matched, key=lambda item: item[0])[1]


def _read_metadata_date(path: Path, field: str) -> date | None:
    """Read a date-valued Markdown metadata field."""
    value = _read_metadata_value(path, field)
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _read_metadata_value(path: Path, field: str) -> str:
    """Read one Markdown metadata field as text."""
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return ''
    markdown_value = _read_markdown_metadata_value(lines, field)
    if markdown_value:
        return markdown_value
    return _read_frontmatter_value(lines, field)


def _format_freshness_issue(row: _FreshnessRow) -> str:
    """Render one freshness finding."""
    if row.issue == 'missing metadata':
        return f'{row.path}: missing {row.metadata_field} metadata (class={row.doc_class})'
    return (
        f'{row.path}: {row.metadata_field} {row.last_updated} is {row.age_days} days old; '
        f'exceeds {row.max_age_days}-day freshness budget (class={row.doc_class})'
    )


def _write_archive_candidates_report(
    root: Path,
    rows: Sequence[_FreshnessRow],
    *,
    selected_count: int,
) -> Path:
    """Write a JSON archive-candidate report for freshness findings."""
    payload = build_docs_report_payload(
        {},
        static_fields={
            'summary': {
                'selected': selected_count,
                'candidates': len(rows),
                'stale_age': sum(1 for row in rows if row.issue == 'stale age'),
                'missing_metadata': sum(1 for row in rows if row.issue == 'missing metadata'),
            },
            'candidates': [row.as_report_row() for row in rows],
        },
    )
    return write_json_document_output(
        root,
        ARCHIVE_CANDIDATES_REPORT,
        payload,
        indent=2,
        ensure_ascii=True,
    )


def _changed_freshness_paths(
    root: Path,
    args: object,
    classes: Sequence[_DocClass],
) -> list[Path]:
    base = str(getattr(args, 'base', '') or '').strip() or None
    head = str(getattr(args, 'head', '') or '').strip() or None
    try:
        changed = resolve_changed_scope_paths(root, base=base, head=head, include_untracked=True)
    except RuntimeError:
        return []
    return collect_changed_markdown_targets(
        changed,
        root=root,
        include_ssot=True,
        include_path=lambda path, _rel: _match_doc_class(path, classes, root) is not None,
    )


def _matching_doc_class_score(rel: str, doc_class: _DocClass) -> int:
    scores = [
        _pattern_specificity(pattern)
        for pattern in doc_class.patterns
        if matches_any_path_glob(rel, (pattern,))
    ]
    return max(scores, default=-1)


def _pattern_specificity(pattern: str) -> int:
    return sum(1 for char in pattern if char not in '*?[]')


def _read_markdown_metadata_value(lines: Sequence[str], field: str) -> str:
    pattern = re.compile(rf'^- \*\*{re.escape(field)}\*\*:\s*(.+?)\s*$')
    for line in lines:
        match = pattern.match(line.strip())
        if match:
            return match.group(1).strip()
    return ''


def _read_frontmatter_value(lines: Sequence[str], field: str) -> str:
    if not lines or lines[0].strip() != '---':
        return ''
    prefix = f'{field}:'
    for line in lines[1:]:
        stripped = line.strip()
        if stripped == '---':
            return ''
        if stripped.startswith(prefix):
            return stripped[len(prefix) :].strip().strip('\'"')
    return ''


def _format_rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
