"""DocOS registry document reconciliation.

Responsibility: turn filesystem Markdown state plus registry history into normalized registry rows.
Usage: import from DocOS registry materialization and sync flows.
Boundary: no file writes; materialization and CLI dispatch live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path
from re import Match

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.docos.control_plane import resolve_redirect_target
from di_effect_tooling.docs.docos.registry.models import REGISTRY_DOCUMENT_RELATION_KEYS
from di_effect_tooling.docs.docos.runtime.clock import utc_today
from di_effect_tooling.repo.paths.strings import normalize_rel_path

# ============================================================================
# Types and Constants
# ============================================================================

_DOC_ID_RE = re.compile(r'^DOC-([A-Z0-9]+)-(\d{3,})$')
_HEADING_RE = re.compile(r'^#\s+(.+?)\s*$', re.MULTILINE)
_STATUS_LINE_RE = re.compile(
    r'^(?:status|-\s+\*\*Status\*\*):\s*(.+?)\s*$', re.IGNORECASE | re.MULTILINE
)
_BODY_STATUS_LINE_RE = re.compile(
    r'^-\s+\*\*Status\*\*:[ \t]*(.+?)\s*$', re.IGNORECASE | re.MULTILINE
)
_MARKDOWN_LINK_RE = re.compile(r'^\[`?([^`\]]+)`?\]\([^)]+\)$')
_DEFAULT_OWNER = 'architecture-committee'
_REGISTRY_STATUSES = {
    'accepted',
    'active',
    'archived',
    'complete',
    'deprecated',
    'draft',
    'superseded',
}
_NON_SOURCE_STATUSES = {'archived', 'deprecated', 'draft', 'superseded'}
_REGISTRY_MD_MIN_CELLS = 4
_REGISTRY_MD_NOTES_CELL_INDEX = 4

# ============================================================================
# Public API
# ============================================================================


def resolve_registry_docs_root(registry_path: Path) -> Path:
    """Return the docs root implied by a registry file path."""
    if registry_path.parent.name == '_meta':
        return registry_path.parent.parent
    return registry_path.parent


def resolve_registry_document_path(
    repo_root: Path, registry_path: Path, document_path: str
) -> Path:
    """Resolve one registry document path from docs-relative or repo-relative input."""
    raw = Path(str(document_path).strip())
    if raw.is_absolute():
        return raw
    normalized = normalize_rel_path(raw.as_posix())
    if normalized.startswith('docs/'):
        return repo_root / normalized
    return resolve_registry_docs_root(registry_path) / normalized


def load_registry_md(path: Path) -> dict[str, dict]:
    """Load the Markdown registry guide table into a path-indexed mapping."""
    if not path.is_file():
        return {}
    rows: dict[str, dict] = {}
    for line in read_lines(path, encoding='utf-8'):
        if not line.startswith('|') or '---' in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) < _REGISTRY_MD_MIN_CELLS or cells[0].lower() in {'doc id', 'doc_id'}:
            continue
        rel_path = _normalize_markdown_path_cell(cells[1])
        if not rel_path:
            continue
        rows[rel_path] = {
            'doc_id': cells[0],
            'path': rel_path,
            'type': cells[2].strip().lower(),
            'status': cells[3].strip().lower(),
            'notes': (
                cells[_REGISTRY_MD_NOTES_CELL_INDEX].strip()
                if len(cells) > _REGISTRY_MD_NOTES_CELL_INDEX
                else ''
            ),
        }
    return rows


def sync_documents(
    *,
    existing: Mapping[str, Mapping[str, object]],
    current_paths: Sequence[Path],
    domains: Sequence[Mapping[str, object]],
    ssot_root: Path,
    prune: bool,
    redirects: Sequence[Mapping[str, str]] = (),
    scope_rel_paths: Sequence[str] | None = None,
    current_rel_paths: set[str] | None = None,
) -> list[dict]:
    """Reconcile current Markdown files into canonical registry document rows."""
    normalized_existing = _normalize_existing(existing)
    scope = {normalize_rel_path(path) for path in scope_rel_paths or []}
    scoped = bool(scope_rel_paths)
    existing_paths = set(normalized_existing)
    current_scope_rel_paths = current_rel_paths or _current_rel_path_set(ssot_root, current_paths)
    next_ids = _next_doc_ids(normalized_existing.values())
    result: dict[str, dict] = {}

    for rel_path, row in normalized_existing.items():
        if scoped:
            if rel_path in scope and prune and rel_path not in current_scope_rel_paths:
                continue
            if rel_path not in scope:
                result[rel_path] = dict(row)
                result[rel_path].setdefault('path', rel_path)
        elif not prune:
            result[rel_path] = dict(row)
            result[rel_path].setdefault('path', rel_path)

    redirected_existing = _build_redirected_existing_index(normalized_existing, redirects)
    for path in sorted(current_paths):
        rel_path = _relative_doc_path(ssot_root, path)
        if scoped and rel_path not in scope:
            continue
        domain = _select_domain(rel_path, domains)
        domain_code = _domain_code(domain)
        seed = _select_existing_seed(
            rel_path,
            normalized_existing=normalized_existing,
            redirected_existing=redirected_existing,
        )
        doc_id = _resolve_doc_id(seed, domain_code, next_ids)
        if doc_id is None:
            doc_id = _allocate_doc_id(domain_code, next_ids)
        result[rel_path] = _build_document_row(
            path,
            rel_path=rel_path,
            domain=domain,
            doc_id=doc_id,
            existing=seed,
        )

    if prune and not scoped:
        allowed = {_relative_doc_path(ssot_root, path) for path in current_paths}
        allowed.update(
            path for path in existing_paths if resolve_redirect_target(path, redirects) in allowed
        )
        result = {path: row for path, row in result.items() if path in allowed}

    return [result[path] for path in sorted(result)]


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_markdown_path_cell(value: str) -> str:
    match = _MARKDOWN_LINK_RE.match(value.strip())
    if match:
        value = match.group(1)
    return normalize_rel_path(value.strip('` '))


def _normalize_existing(existing: Mapping[str, Mapping[str, object]]) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for raw_path, raw_row in existing.items():
        rel_path = normalize_rel_path(str(raw_row.get('path', raw_path)))
        if not rel_path:
            continue
        row = dict(raw_row)
        row['path'] = rel_path
        rows[rel_path] = row
    return rows


def _current_rel_path_set(ssot_root: Path, paths: Sequence[Path]) -> set[str]:
    return {_relative_doc_path(ssot_root, path) for path in paths}


def _relative_doc_path(ssot_root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(ssot_root.resolve()).as_posix()
    except ValueError:
        raw = normalize_rel_path(path.as_posix())
        prefix = normalize_rel_path(ssot_root.as_posix()) + '/'
        return raw.removeprefix(prefix)


def _build_redirected_existing_index(
    existing: Mapping[str, dict],
    redirects: Sequence[Mapping[str, str]],
) -> dict[str, dict]:
    redirected: dict[str, dict] = {}
    redirect_rows = [dict(item) for item in redirects]
    for rel_path, row in existing.items():
        target = resolve_redirect_target(rel_path, redirect_rows)
        if target != rel_path:
            redirected[target] = row
    return redirected


def _select_existing_seed(
    rel_path: str,
    *,
    normalized_existing: Mapping[str, dict],
    redirected_existing: Mapping[str, dict],
) -> dict:
    return dict(normalized_existing.get(rel_path) or redirected_existing.get(rel_path) or {})


def _next_doc_ids(rows: Iterable[Mapping[str, object]]) -> dict[str, int]:
    next_ids: dict[str, int] = {}
    for row in rows:
        match = _DOC_ID_RE.match(str(row.get('doc_id', '')).strip())
        if match is None:
            continue
        code = match.group(1)
        next_ids[code] = max(next_ids.get(code, 0), int(match.group(2)) + 1)
    return next_ids


def _resolve_doc_id(
    row: Mapping[str, object],
    domain_code: str,
    next_ids: Mapping[str, int],
) -> str | None:
    value = str(row.get('doc_id', '')).strip()
    match = _DOC_ID_RE.match(value)
    if match is None or match.group(1) != domain_code:
        return None
    _ = next_ids
    return value


def _allocate_doc_id(domain_code: str, next_ids: dict[str, int]) -> str:
    next_value = next_ids.get(domain_code, 1)
    next_ids[domain_code] = next_value + 1
    return f'DOC-{domain_code}-{next_value:03d}'


def _build_document_row(
    path: Path,
    *,
    rel_path: str,
    domain: Mapping[str, object],
    doc_id: str,
    existing: Mapping[str, object],
) -> dict:
    domain_code = _domain_code(domain)
    status = _resolve_status(path, rel_path, existing)
    doc_type = _resolve_doc_type(rel_path, domain, existing)
    owner = str(existing.get('owner') or domain.get('default_owner') or _DEFAULT_OWNER)
    review_after = str(existing.get('review_after') or _default_review_after())
    source_of_truth = _resolve_source_of_truth(existing, status, doc_type)
    row: dict[str, object] = {
        'doc_id': doc_id,
        'path': rel_path,
        'title': _resolve_title(path, rel_path),
        'type': doc_type,
        'domain': domain_code,
        'status': status,
        'owner': owner,
        'review_after': review_after,
        'source_of_truth': source_of_truth,
        'knowledge_class': _resolve_knowledge_class(existing, rel_path, status, doc_type),
        'authority': _resolve_authority(existing, rel_path, status, source_of_truth),
        'render': _resolve_render(existing, rel_path),
        'portal': _resolve_portal(existing, rel_path, status, doc_type, source_of_truth),
        'notes': str(existing.get('notes') or ''),
    }
    row.update(_preserved_relation_metadata(existing))
    return row


def _preserved_relation_metadata(existing: Mapping[str, object]) -> dict[str, object]:
    metadata: dict[str, object] = {}
    for key in REGISTRY_DOCUMENT_RELATION_KEYS:
        if key not in existing:
            continue
        value = existing[key]
        if _has_relation_value(value):
            metadata[key] = value
    return metadata


def _has_relation_value(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, Sequence):
        return bool(value)
    return True


def _select_domain(path: str, domains: Sequence[Mapping[str, object]]) -> Mapping[str, object]:
    candidates: list[tuple[int, Mapping[str, object]]] = []
    for domain in domains:
        candidates.extend(
            (len(prefix), domain) for prefix in _domain_prefixes(domain) if path.startswith(prefix)
        )
    if candidates:
        return sorted(candidates, key=lambda item: item[0], reverse=True)[0][1]
    for domain in domains:
        if '' in _domain_prefixes(domain):
            return domain
    return {'code': 'ROOT', 'name': 'Root', 'prefixes': ['']}


def _domain_prefixes(domain: Mapping[str, object]) -> list[str]:
    raw = domain.get('prefixes', [''])
    if not isinstance(raw, list):
        raw = ['']
    return [normalize_rel_path(str(prefix)).rstrip('/') + '/' if prefix else '' for prefix in raw]


def _domain_code(domain: Mapping[str, object]) -> str:
    return str(domain.get('code') or 'ROOT').strip().upper()


def _resolve_title(path: Path, rel_path: str) -> str:
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        content = ''
    match = _HEADING_RE.search(content)
    if match:
        return match.group(1).strip()
    return Path(rel_path).stem.replace('-', ' ').replace('_', ' ').title()


def _resolve_status(path: Path, rel_path: str, existing: Mapping[str, object]) -> str:
    raw_existing_status = str(existing.get('status') or '').strip()
    existing_status = _normalize_status(raw_existing_status) if raw_existing_status else ''
    if existing_status and existing_status not in _REGISTRY_STATUSES:
        existing_status = ''
    declared = _read_declared_status(path, rel_path)
    declared_status = _normalize_status(declared) if declared else ''
    if declared_status and declared_status not in _REGISTRY_STATUSES:
        declared_status = ''
    if '/archive/' in f'/{rel_path}':
        if existing_status and existing_status != 'active':
            return existing_status
        if declared_status and declared_status != 'active':
            return declared_status
        return 'archived'
    if existing_status:
        return existing_status
    if declared_status:
        return declared_status
    return 'active'


def _read_declared_status(path: Path, rel_path: str) -> str:
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return ''
    match = _declared_status_match(content, rel_path)
    if match is None:
        return ''
    return match.group(1).split('|', 1)[0].strip()


def _declared_status_match(content: str, rel_path: str) -> Match[str] | None:
    if _is_primary_decision_record_path(rel_path):
        return _BODY_STATUS_LINE_RE.search(content)
    return _STATUS_LINE_RE.search(content)


def _normalize_status(value: str) -> str:
    normalized = value.strip().lower().replace(' ', '-')
    return normalized or 'active'


def _resolve_doc_type(
    rel_path: str,
    domain: Mapping[str, object],
    existing: Mapping[str, object],
) -> str:
    domain_code = _domain_code(domain)
    decision_type = (
        'decision'
        if _is_decision_record_path(rel_path, domain_code)
        else _decision_support_doc_type(rel_path, domain_code)
    )
    if decision_type:
        return decision_type
    existing_type = str(existing.get('type') or '').strip().lower()
    if existing_type:
        return existing_type
    if _is_template_path(rel_path):
        return 'template'
    if Path(rel_path).name.lower() in {'readme.md', 'index.md'}:
        return 'index'
    default_type = existing.get('type') or domain.get('default_type')
    if default_type:
        return str(default_type).strip().lower()
    if '/accepted/' in f'/{rel_path}':
        return 'spec'
    if rel_path.startswith('guides/'):
        return 'guide'
    return 'spec'


def _decision_support_doc_type(rel_path: str, domain_code: str) -> str:
    if domain_code not in {'ADR', 'DEC'}:
        return ''
    prefix = domain_code.lower()
    family_root = f'decisions/{prefix}'
    lowered = rel_path.lower()
    if lowered in {f'{family_root}/readme.md', f'{family_root}/{prefix}-index.md'}:
        return 'index'
    if lowered in {
        f'{family_root}/{prefix}-code-links.md',
        f'{family_root}/{prefix}-dependency-map.md',
    }:
        return 'reference'
    return ''


def _is_decision_record_path(rel_path: str, domain_code: str) -> bool:
    prefix = domain_code.lower()
    if domain_code not in {'ADR', 'DEC'}:
        return False
    lowered = rel_path.lower()
    family_root = f'decisions/{prefix}'
    return lowered.startswith(
        (
            f'{family_root}/accepted/{prefix}-',
            f'{family_root}/archive/{prefix}-',
        )
    ) and bool(
        re.match(
            rf'^{family_root}/(?:accepted|archive)/{prefix}-\d{{3}}-[^/]+\.md$',
            lowered,
        )
    )


def _is_primary_decision_record_path(rel_path: str) -> bool:
    lowered = rel_path.lower()
    return bool(
        re.match(
            r'^decisions/(adr|dec)/(?:accepted|archive)/\1-\d{3}-[^/]+\.md$',
            lowered,
        )
    )


def _is_template_path(rel_path: str) -> bool:
    lowered = rel_path.lower()
    return '/templates/' in f'/{lowered}' or lowered.endswith('-template.md')


def _resolve_source_of_truth(existing: Mapping[str, object], status: str, doc_type: str) -> bool:
    if 'source_of_truth' in existing:
        return bool(existing.get('source_of_truth'))
    _ = doc_type
    return status not in _NON_SOURCE_STATUSES


def _resolve_knowledge_class(
    existing: Mapping[str, object],
    rel_path: str,
    status: str,
    doc_type: str,
) -> str:
    existing_value = str(existing.get('knowledge_class') or '').strip()
    if existing_value:
        return existing_value
    if _is_archival_record(rel_path, status, doc_type):
        return 'archival'
    if doc_type in {'decision', 'spec', 'reference', 'index'}:
        return 'normative'
    if doc_type in {'guide', 'how-to', 'tutorial', 'template', 'plan'}:
        return 'procedural'
    return 'descriptive'


def _resolve_authority(
    existing: Mapping[str, object],
    rel_path: str,
    status: str,
    source_of_truth: bool,
) -> str:
    existing_value = str(existing.get('authority') or '').strip()
    if existing_value:
        return existing_value
    if _is_archival_record(rel_path, status, ''):
        return 'historical'
    if rel_path.startswith('_generated/'):
        return 'derived'
    return 'canonical' if source_of_truth else 'derived'


def _resolve_render(existing: Mapping[str, object], rel_path: str) -> str:
    existing_value = str(existing.get('render') or '').strip()
    if existing_value:
        return existing_value
    return 'sphinx' if Path(rel_path).suffix.lower() == '.md' else 'skip'


def _resolve_portal(
    existing: Mapping[str, object],
    rel_path: str,
    status: str,
    doc_type: str,
    source_of_truth: bool,
) -> bool:
    if 'portal' in existing:
        return bool(existing.get('portal'))
    if not source_of_truth:
        return False
    if rel_path.startswith('_generated/'):
        return False
    if _is_archival_record(rel_path, status, doc_type):
        return False
    return doc_type != 'template'


def _is_archival_record(rel_path: str, status: str, doc_type: str) -> bool:
    return (
        status in {'archived', 'deprecated', 'superseded'}
        or doc_type == 'archive'
        or '/archive/' in f'/{rel_path}'
    )


def _default_review_after() -> str:
    return (utc_today() + timedelta(days=180)).isoformat()
