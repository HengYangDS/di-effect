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
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.docs.artifacts.manifest import build_agent_manifest_payload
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
_DEFAULT_STABLE_PATHS = Path('docs/_meta/stable_paths.toml')
_GENERATED_DOCOS_OUTPUTS = (
    'docs/_meta/agent_manifest.json',
    'docs/_meta/catalog.json',
    'docs/_meta/fact_ledger.json',
)
_OPENSPEC_CAPABILITY_PART_INDEX = 2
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
    subject_closures = _subject_closures(
        root,
        registry_path=registry_path or _DEFAULT_REGISTRY,
        documents=documents,
        entries=entries,
        canonical_subjects=canonical_subjects,
    )
    issues = _issue_candidates(entries, relation_edges, canonical_subjects)

    return {
        'generated': True,
        'source': str(registry_path or _DEFAULT_REGISTRY),
        'entry_count': len(entries),
        'summary': _summary(entries, relation_edges, canonical_subjects, subject_closures),
        'issue_count': len(issues),
        'issues': issues,
        'canonical_subjects': canonical_subjects,
        'subject_closure_count': len(subject_closures),
        'subject_closures': subject_closures,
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
    subject_closures: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        'existing_count': sum(1 for entry in entries if entry.get('exists', False)),
        'missing_count': sum(1 for entry in entries if not entry.get('exists', False)),
        'relation_edge_count': len(relation_edges),
        'canonical_subject_count': len(canonical_subjects),
        'subject_closure_count': len(subject_closures),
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


def _subject_closures(
    root: Path,
    *,
    registry_path: Path,
    documents: list[dict],
    entries: list[dict[str, Any]],
    canonical_subjects: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    closures: dict[str, dict[str, Any]] = {}
    entry_by_path = {str(entry.get('path', '')): entry for entry in entries}
    canonical_by_subject = {str(row['subject']): row for row in canonical_subjects}

    _merge_registry_document_closures(closures, documents, registry_path)
    _merge_canonical_owner_closures(closures, canonical_by_subject)
    _merge_openspec_capability_closures(root, closures)
    _merge_agent_manifest_closures(root, registry_path, closures, entry_by_path)
    _finalize_subject_closures(closures)

    return [closures[key] for key in sorted(closures)]


def _merge_registry_document_closures(
    closures: dict[str, dict[str, Any]],
    documents: list[dict],
    registry_path: Path,
) -> None:
    for entry in documents:
        path = str(entry.get('path', '')).strip()
        if not path:
            continue
        for subject in _entry_subject_ids(entry):
            _merge_registry_document_subject(
                closures,
                entry,
                subject=subject,
                path=path,
                registry_path=registry_path,
            )


def _merge_registry_document_subject(
    closures: dict[str, dict[str, Any]],
    entry: dict,
    *,
    subject: str,
    path: str,
    registry_path: Path,
) -> None:
    closure = _closure(closures, subject)
    _append_unique(closure['human_surfaces'], path)
    if subject in string_sequence(entry.get('canonical_for')):
        _append_unique(closure['authority_sources'], path)
        _append_unique(closure['contract_sources'], str(registry_path))
        _append_unique(closure['machine_inputs'], str(registry_path))
    for key in ('derived_from', 'supersedes', 'superseded_by', 'evidence_refs'):
        for target in string_sequence(entry.get(key)):
            _append_unique(closure['transition_sources'], _normalize_relation_target(target))


def _merge_canonical_owner_closures(
    closures: dict[str, dict[str, Any]],
    canonical_by_subject: dict[str, dict[str, Any]],
) -> None:
    for subject, row in canonical_by_subject.items():
        closure = _closure(closures, subject)
        owners = [str(item) for item in row.get('owners', [])]
        for owner in owners:
            _append_unique(closure['authority_sources'], owner)
            _append_unique(closure['human_surfaces'], owner)
        _resolve_owner_surface(closure, owners)


def _resolve_owner_surface(closure: dict[str, Any], owners: list[str]) -> None:
    if len(owners) == 1:
        closure['owner_surface'] = owners[0]
    elif len(owners) > 1:
        _append_unique(closure['gaps'], 'owner_surface_duplicate')


def _finalize_subject_closures(closures: dict[str, dict[str, Any]]) -> None:
    for closure in closures.values():
        if not closure['owner_surface'] and closure['authority_sources']:
            closure['owner_surface'] = str(closure['authority_sources'][0])
        _append_unique(closure['derived_outputs'], 'docs/_meta/fact_ledger.json')
        _record_missing_closure_fields(closure)
        _sort_closure_lists(closure)


def _entry_subject_ids(entry: dict) -> list[str]:
    subjects = list(string_sequence(entry.get('canonical_for')))
    subject = str(entry.get('subject', '')).strip()
    if subject:
        subjects.append(subject)
    return _unique_strings(subjects)


def _merge_openspec_capability_closures(
    root: Path,
    closures: dict[str, dict[str, Any]],
) -> None:
    capabilities = _openspec_capabilities(root)
    active_changes = _active_change_specs(root)
    for capability_id, payload in capabilities.items():
        subject = str(payload.get('owner_object') or '').strip()
        if not subject:
            subject = capability_id
        closure = _closure(closures, subject)
        capability_path = f'openspec/specs/{capability_id}/capability.toml'
        spec_path = f'openspec/specs/{capability_id}/spec.md'
        _append_unique(closure['contract_sources'], capability_path)
        _append_unique(closure['machine_inputs'], capability_path)
        if (root / spec_path).is_file():
            _append_unique(closure['authority_sources'], spec_path)
            _append_unique(closure['contract_sources'], spec_path)
            _append_unique(closure['human_surfaces'], spec_path)
            if not closure['owner_surface']:
                closure['owner_surface'] = spec_path
        else:
            _append_unique(closure['gaps'], 'openspec_spec')
        for change_spec in active_changes.get(capability_id, []):
            _append_unique(closure['transition_sources'], change_spec)


def _merge_agent_manifest_closures(
    root: Path,
    registry_path: Path,
    closures: dict[str, dict[str, Any]],
    entry_by_path: dict[str, dict[str, Any]],
) -> None:
    capability_subjects = _capability_subjects(root)
    manifest = build_agent_manifest_payload(
        root,
        stable_paths_file=_DEFAULT_STABLE_PATHS,
        registry_file=registry_path,
    )
    _merge_manifest_stable_paths(
        closures,
        manifest.get('stable_paths', []),
        entry_by_path=entry_by_path,
        capability_subjects=capability_subjects,
    )
    _merge_manifest_machine_docs(
        closures,
        manifest.get('machine_docs', []),
        entry_by_path=entry_by_path,
        capability_subjects=capability_subjects,
    )


def _merge_manifest_stable_paths(
    closures: dict[str, dict[str, Any]],
    stable_paths: object,
    *,
    entry_by_path: dict[str, dict[str, Any]],
    capability_subjects: dict[str, str],
) -> None:
    if not isinstance(stable_paths, list):
        return
    for item in stable_paths:
        if not isinstance(item, dict):
            continue
        manifest_item = cast('dict[str, Any]', item)
        path = str(manifest_item.get('path', '')).strip()
        if not path:
            continue
        for subject in _subjects_for_path(path, entry_by_path, capability_subjects):
            closure = _closure(closures, subject)
            _append_unique(closure['agent_surfaces'], path)
            _append_unique(closure['machine_inputs'], 'docs/_meta/stable_paths.toml')


def _merge_manifest_machine_docs(
    closures: dict[str, dict[str, Any]],
    machine_docs: object,
    *,
    entry_by_path: dict[str, dict[str, Any]],
    capability_subjects: dict[str, str],
) -> None:
    if not isinstance(machine_docs, list):
        return
    for item in machine_docs:
        if isinstance(item, dict):
            _merge_manifest_machine_doc(
                closures,
                cast('dict[str, Any]', item),
                entry_by_path=entry_by_path,
                capability_subjects=capability_subjects,
            )


def _merge_manifest_machine_doc(
    closures: dict[str, dict[str, Any]],
    item: dict[str, Any],
    *,
    entry_by_path: dict[str, dict[str, Any]],
    capability_subjects: dict[str, str],
) -> None:
    path = str(item.get('path', '')).strip()
    if not path:
        return
    subjects = _machine_doc_subjects(path, item, entry_by_path, capability_subjects)
    for subject in subjects:
        closure = _closure(closures, subject)
        _append_unique(closure['agent_surfaces'], path)
        _append_unique(closure['machine_inputs'], path)
        meta_path = str(item.get('meta_path', '')).strip()
        if meta_path:
            _append_unique(closure['machine_inputs'], meta_path)
    _merge_generated_docos_output(closures, path)


def _merge_generated_docos_output(
    closures: dict[str, dict[str, Any]],
    path: str,
) -> None:
    if path not in _GENERATED_DOCOS_OUTPUTS:
        return
    for subject in ('docos', 'docos-operating-model', 'docos-design'):
        closure = _closure(closures, subject)
        _append_unique(closure['agent_surfaces'], path)
        _append_unique(closure['derived_outputs'], path)


def _subjects_for_path(
    path: str,
    entry_by_path: dict[str, dict[str, Any]],
    capability_subjects: dict[str, str],
) -> list[str]:
    docs_relative = path.removeprefix('docs/')
    entry = entry_by_path.get(path) or entry_by_path.get(docs_relative)
    if entry:
        return _entry_subject_ids(entry)
    if path in _GENERATED_DOCOS_OUTPUTS or path.startswith('docs/_meta/'):
        return ['docos']
    if path.startswith('openspec/'):
        capability_id = _openspec_capability_id_from_path(path)
        if capability_id:
            return [capability_subjects.get(capability_id, capability_id)]
        return []
    return []


def _machine_doc_subjects(
    path: str,
    item: dict[str, Any],
    entry_by_path: dict[str, dict[str, Any]],
    capability_subjects: dict[str, str],
) -> list[str]:
    subjects = _subjects_for_path(path, entry_by_path, capability_subjects)
    subjects.extend(string_sequence(item.get('canonical_for')))
    subject = str(item.get('subject', '')).strip()
    if subject:
        subjects.append(subject)
    if path.startswith('openspec/specs/'):
        capability_id = _openspec_capability_id_from_path(path)
        if capability_id:
            subjects.append(capability_subjects.get(capability_id, capability_id))
    if path.startswith('skills/'):
        subjects.append('agent-surfaces')
    return _unique_strings(subjects)


def _openspec_capability_id_from_path(path: str) -> str:
    parts = Path(path).parts
    if len(parts) <= _OPENSPEC_CAPABILITY_PART_INDEX:
        return ''
    return parts[_OPENSPEC_CAPABILITY_PART_INDEX]


def _openspec_capabilities(root: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for capability_path in sorted((root / 'openspec' / 'specs').glob('*/capability.toml')):
        capability_id = capability_path.parent.name
        rows[capability_id] = load_optional_toml_mapping(capability_path)
    return rows


def _capability_subjects(root: Path) -> dict[str, str]:
    rows: dict[str, str] = {}
    for capability_id, payload in _openspec_capabilities(root).items():
        subject = str(payload.get('owner_object') or '').strip()
        rows[capability_id] = subject or capability_id
    return rows


def _active_change_specs(root: Path) -> dict[str, list[str]]:
    rows: dict[str, list[str]] = defaultdict(list)
    changes_root = root / 'openspec' / 'changes'
    for spec_path in sorted(changes_root.glob('*/specs/*/spec.md')):
        capability_id = spec_path.parent.name
        rows[capability_id].append(spec_path.relative_to(root).as_posix())
    return rows


def _closure(closures: dict[str, dict[str, Any]], subject: str) -> dict[str, Any]:
    normalized = subject.strip()
    if normalized not in closures:
        closures[normalized] = {
            'subject_id': normalized,
            'owner_surface': '',
            'authority_sources': [],
            'contract_sources': [],
            'transition_sources': [],
            'proof_commands': [],
            'human_surfaces': [],
            'agent_surfaces': [],
            'machine_inputs': [],
            'derived_outputs': [],
            'chronicle_refs': [],
            'gaps': [],
        }
    return closures[normalized]


def _record_missing_closure_fields(closure: dict[str, Any]) -> None:
    if not closure['owner_surface']:
        _append_unique(closure['gaps'], 'owner_surface')
    for key in (
        'authority_sources',
        'contract_sources',
        'transition_sources',
        'proof_commands',
        'human_surfaces',
        'agent_surfaces',
        'machine_inputs',
        'chronicle_refs',
    ):
        if not closure[key]:
            _append_unique(closure['gaps'], key)


def _sort_closure_lists(closure: dict[str, Any]) -> None:
    for key, value in closure.items():
        if isinstance(value, list):
            closure[key] = sorted(_unique_strings(value))


def _append_unique(values: list[str], value: str) -> None:
    normalized = str(value).strip()
    if normalized and normalized not in values:
        values.append(normalized)


def _unique_strings(values: list[str]) -> list[str]:
    rows: list[str] = []
    for value in values:
        _append_unique(rows, value)
    return rows
