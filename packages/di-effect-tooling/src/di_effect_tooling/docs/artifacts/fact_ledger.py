"""Documentation fact-ledger generation helpers.

Responsibility: Build the machine-readable DocOS fact ledger from registry metadata.
Usage: Import ``generate_fact_ledger`` from DocOS artifact builders and CI checks.
Boundary: Reads and writes local repo files only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from collections import defaultdict
from pathlib import Path
from typing import Any

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.docos.registry.documents import resolve_registry_document_path
from di_effect_tooling.docs.docos.registry.models import REGISTRY_DOCUMENT_RELATION_KEYS
from di_effect_tooling.repo.paths.strings import normalize_rel_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/fact_ledger.json')
_PATH_RELATION_KEYS = (
    'derived_from',
    'supersedes',
    'superseded_by',
    'evidence_refs',
)
_CORE_ENTRY_KEYS = (
    'doc_id',
    'path',
    'title',
    'type',
    'domain',
    'status',
    'owner',
    'source_of_truth',
    'knowledge_class',
    'authority',
    'render',
    'portal',
)

# ============================================================================
# Public API
# ============================================================================


def build_fact_ledger_payload(
    root: Path,
    *,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """Build one in-memory ``fact_ledger.json`` payload."""
    reg_file = root / (registry_path or _DEFAULT_REGISTRY)
    documents = iter_registry_documents(load_toml_mapping(reg_file))
    path_index = _path_index(documents)
    relation_edges = _relation_edges(root, reg_file, documents, path_index)
    inbound_counts = Counter(str(edge['target']) for edge in relation_edges)
    entries = [
        _ledger_entry(root, reg_file, entry, inbound_counts[str(entry.get('path', ''))])
        for entry in sorted(documents, key=lambda item: str(item.get('path', '')))
    ]
    canonical_subjects = _canonical_subjects(documents)
    issues = _issue_candidates(entries, relation_edges, canonical_subjects)

    return {
        'generated': True,
        'source': str(registry_path or _DEFAULT_REGISTRY),
        'entry_count': len(entries),
        'summary': _summary(entries, relation_edges, canonical_subjects),
        'issue_count': len(issues),
        'issues': issues,
        'canonical_subjects': canonical_subjects,
        'relation_edges': relation_edges,
        'entries': entries,
    }


def render_fact_ledger(
    root: Path,
    *,
    registry_path: Path | None = None,
) -> str:
    """Render ``fact_ledger.json`` as normalized JSON text."""
    ledger = build_fact_ledger_payload(root, registry_path=registry_path)
    return dump_json_document(ledger, indent=2, ensure_ascii=True) + '\n'


def generate_fact_ledger(
    root: Path,
    *,
    registry_path: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    """Build ``fact_ledger.json`` from registry metadata."""
    out_file = root / (output_path or _DEFAULT_OUTPUT)
    write_text_path(
        out_file,
        render_fact_ledger(root, registry_path=registry_path),
        encoding='utf-8',
        newline='\n',
    )
    return out_file


# ============================================================================
# Private Helpers
# ============================================================================


def _path_index(documents: list[dict]) -> set[str]:
    return {str(entry.get('path', '')).strip() for entry in documents if entry.get('path')}


def _relation_edges(
    root: Path,
    registry_path: Path,
    documents: list[dict],
    path_index: set[str],
) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    for entry in documents:
        source = str(entry.get('path', '')).strip()
        if not source:
            continue
        for relation in _PATH_RELATION_KEYS:
            for raw_target in string_sequence(entry.get(relation)):
                target = _normalize_relation_target(raw_target)
                if not target:
                    continue
                target_file = target.split('#', 1)[0]
                target_path = resolve_registry_document_path(root, registry_path, target_file)
                edges.append(
                    {
                        'source': source,
                        'relation': relation,
                        'target': target,
                        'target_registered': target_file in path_index,
                        'target_exists': target_path.is_file(),
                    }
                )
    edges.sort(
        key=lambda item: (
            str(item['source']),
            str(item['relation']),
            str(item['target']),
        )
    )
    return edges


def _ledger_entry(
    root: Path,
    registry_path: Path,
    entry: dict,
    inbound_relation_count: int,
) -> dict[str, Any]:
    path = str(entry.get('path', ''))
    full = resolve_registry_document_path(root, registry_path, path)
    row: dict[str, Any] = {key: entry[key] for key in _CORE_ENTRY_KEYS if key in entry}
    row.update(
        {
            'exists': full.is_file(),
            'size_bytes': full.stat().st_size if full.is_file() else 0,
            'inbound_relation_count': inbound_relation_count,
            'outbound_relation_count': _outbound_relation_count(entry),
        }
    )
    for key in REGISTRY_DOCUMENT_RELATION_KEYS:
        if key in entry:
            row[key] = entry[key]
    return row


def _canonical_subjects(documents: list[dict]) -> list[dict[str, Any]]:
    owners: dict[str, list[str]] = defaultdict(list)
    for entry in documents:
        path = str(entry.get('path', '')).strip()
        for subject in string_sequence(entry.get('canonical_for')):
            normalized = subject.strip()
            if normalized and path:
                owners[normalized].append(path)
    rows = [
        {
            'subject': subject,
            'owners': sorted(paths),
            'owner_count': len(paths),
            'duplicate': len(paths) > 1,
        }
        for subject, paths in owners.items()
    ]
    rows.sort(key=lambda item: str(item['subject']))
    return rows


def _issue_candidates(
    entries: list[dict[str, Any]],
    relation_edges: list[dict[str, Any]],
    canonical_subjects: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = [
        {'kind': 'missing_document', 'path': entry.get('path', '')}
        for entry in entries
        if not entry.get('exists', False)
    ]
    for edge in relation_edges:
        if not edge.get('target_registered', False):
            issues.append(
                {
                    'kind': 'unregistered_relation_target',
                    'source': edge['source'],
                    'relation': edge['relation'],
                    'target': edge['target'],
                }
            )
        elif not edge.get('target_exists', False):
            issues.append(
                {
                    'kind': 'missing_relation_target',
                    'source': edge['source'],
                    'relation': edge['relation'],
                    'target': edge['target'],
                }
            )
    issues.extend(
        {
            'kind': 'duplicate_canonical_subject',
            'subject': subject['subject'],
            'owners': subject['owners'],
        }
        for subject in canonical_subjects
        if subject.get('duplicate', False)
    )
    issues.sort(key=lambda item: dump_json_document(item, indent=None, ensure_ascii=True))
    return issues


def _summary(
    entries: list[dict[str, Any]],
    relation_edges: list[dict[str, Any]],
    canonical_subjects: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        'existing_count': sum(1 for entry in entries if entry.get('exists', False)),
        'missing_count': sum(1 for entry in entries if not entry.get('exists', False)),
        'relation_edge_count': len(relation_edges),
        'canonical_subject_count': len(canonical_subjects),
        'duplicate_canonical_subject_count': sum(
            1 for subject in canonical_subjects if subject.get('duplicate', False)
        ),
        'by_domain': _counter_mapping(entries, 'domain'),
        'by_status': _counter_mapping(entries, 'status'),
        'by_type': _counter_mapping(entries, 'type'),
        'by_authority': _counter_mapping(entries, 'authority'),
        'by_knowledge_class': _counter_mapping(entries, 'knowledge_class'),
    }


def _counter_mapping(entries: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts = Counter(str(entry.get(key) or 'unset') for entry in entries)
    return {item: counts[item] for item in sorted(counts)}


def _outbound_relation_count(entry: dict) -> int:
    return sum(len(string_sequence(entry.get(key))) for key in _PATH_RELATION_KEYS)


def _normalize_relation_target(target: str) -> str:
    file_part, separator, anchor = target.strip().partition('#')
    normalized = normalize_rel_path(file_part)
    return normalized + (separator + anchor if separator and anchor else '')
