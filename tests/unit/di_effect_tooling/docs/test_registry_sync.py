"""Tests for di_effect_tooling.docs.docos.registry."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.docos.registry.documents as registry_documents
import di_effect_tooling.docs.docos.registry.materialize as registry_materialize
import di_effect_tooling.docs.docos.registry.models as registry_models
import di_effect_tooling.docs.docos.registry.render as registry_render
import di_effect_tooling.docs.docos.registry.scaffold as registry_scaffold
import di_effect_tooling.docs.docos.registry.sync as registry_sync
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Private Helpers
# ============================================================================


def _write_taxonomy(path: Path, *, code: str, name: str, prefixes: list[str]) -> None:
    write_toml_mapping(
        path,
        {'domains': [{'code': code, 'name': name, 'prefixes': prefixes}]},
        ensure_parent=True,
    )


def _summary(**overrides: object) -> dict:
    values = {
        'cached': False,
        'document_count': 0,
        'changed_outputs': [],
        'registry_changed': False,
        'registry_md_changed': False,
    }
    values.update(overrides)
    return values


def _write_doc(root: Path, rel_path: str, content: str) -> Path:
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _write_docs_taxonomy(
    root: Path,
    *,
    code: str = 'GUIDE',
    name: str = 'Guides',
    prefixes: list[str] | None = None,
) -> Path:
    meta_dir = root / 'docs' / '_meta'
    _write_taxonomy(meta_dir / 'taxonomy.toml', code=code, name=name, prefixes=prefixes or [''])
    return meta_dir


def _write_guide_registry(root: Path) -> tuple[Path, Path, Path]:
    docs_root = root / 'docs'
    guide = _write_doc(root, 'docs/guides/guide.md', '# Guide\n')
    meta_dir = _write_docs_taxonomy(root, prefixes=['guides/'])
    return docs_root, meta_dir, guide


def _patch_registry_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    guide: Path,
    *,
    entries: object = None,
    saved: list[dict] | None = None,
) -> None:
    cache = registry_materialize.registry_sync_cache
    monkeypatch.setattr(cache, 'resolve_cache_enabled', lambda: True)
    monkeypatch.setattr(registry_sync, 'collect_paths', lambda _repo, _root: [guide])
    monkeypatch.setattr(
        cache,
        'resolve_cache_path',
        lambda _root: tmp_path / 'var' / 'cache' / 'doc-registry.json',
    )
    monkeypatch.setattr(cache, 'compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        cache,
        'compute_output_fingerprints',
        lambda _paths: {'registry': '123', 'registry_md': '456'},
    )
    monkeypatch.setattr(cache, 'load_entries', lambda *args, **kwargs: entries or {})
    if saved is not None:
        monkeypatch.setattr(cache, 'update_cache', lambda *args, **kwargs: saved.append(kwargs))


def _patch_registry_outputs(monkeypatch: pytest.MonkeyPatch, *, changed: bool) -> None:
    monkeypatch.setattr(registry_render, 'render_registry_toml', lambda *args, **kwargs: '')
    monkeypatch.setattr(registry_render, 'render_registry_md', lambda *args, **kwargs: '')
    monkeypatch.setattr(
        registry_materialize,
        'format_strict_markdown',
        lambda _path, content, *, config_dir=None: content,
    )
    monkeypatch.setattr(registry_materialize, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(
        registry_materialize,
        '_write_or_check',
        lambda path, *args, **kwargs: (changed, path),
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_registry_sync_paths_uses_repo_relative_defaults(tmp_path: Path) -> None:
    paths = registry_sync.resolve_registry_sync_paths(tmp_path)

    assert paths == (
        tmp_path / 'docs',
        tmp_path / 'docs/_meta/taxonomy.toml',
        tmp_path / 'docs/_meta/registry.toml',
        tmp_path / 'docs/operations/registry-guide.md',
        tmp_path / 'docs/_meta/redirects.toml',
    )


def test_render_registry_toml_uses_canonical_ascii_string_escaping() -> None:
    content = registry_render.render_registry_toml(
        documents=[
            {
                'doc_id': 'DOC-GUIDE-001',
                'path': 'guides/cafe.md',
                'title': 'Café',
                'type': 'guide',
                'domain': 'GUIDE',
                'status': 'active',
                'owner': 'architecture-committee',
                'review_after': '',
                'source_of_truth': 'true',
                'notes': '',
            }
        ],
        domains=[{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}],
    )

    assert 'Caf\\u00e9' in content
    assert 'Café' not in content


def test_render_registry_toml_supports_optional_relation_arrays() -> None:
    content = registry_render.render_registry_toml(
        documents=[
            {
                'doc_id': 'DOC-GUIDE-001',
                'path': 'guides/docos.md',
                'title': 'DocOS',
                'type': 'guide',
                'domain': 'GUIDE',
                'status': 'active',
                'owner': 'architecture-committee',
                'review_after': '',
                'source_of_truth': True,
                'knowledge_class': 'procedural',
                'authority': 'canonical',
                'render': 'sphinx',
                'portal': True,
                'subject': 'docos',
                'canonical_for': ['docos'],
                'derived_from': [
                    'operations/blueprint/bp-003-docos-design.md',
                    'guides/reference/documentation-operating-model.md',
                ],
                'supersedes': [],
                'notes': '',
            }
        ],
        domains=[{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}],
    )

    assert 'subject = "docos"' in content
    assert 'canonical_for = ["docos"]' in content
    assert (
        'derived_from = [\n'
        '  "operations/blueprint/bp-003-docos-design.md",\n'
        '  "guides/reference/documentation-operating-model.md",\n'
        ']' in content
    )
    assert 'supersedes =' not in content


def test_resolve_scope_state_tracks_scoped_existing_and_missing_docs(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    guide = docs_root / 'guides' / 'guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# Guide\n', encoding='utf-8')

    current_paths, scope_rel_paths, current_rel_paths = registry_sync.resolve_scope_state(
        tmp_path,
        docs_root,
        [Path('docs/guides/guide.md'), Path('docs/guides/missing.md')],
    )

    assert current_paths == [guide]
    assert scope_rel_paths == ['guides/guide.md', 'guides/missing.md']
    assert current_rel_paths == {'guides/guide.md'}


def test_collect_existing_scope_rel_paths_only_checks_requested_docs(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    guides_dir = docs_root / 'guides'
    guides_dir.mkdir(parents=True, exist_ok=True)
    (guides_dir / 'guide.md').write_text('# Guide\n', encoding='utf-8')

    result = registry_sync.collect_existing_scope_rel_paths(
        docs_root,
        ['guides/guide.md', 'guides/missing.md'],
    )

    assert result == {'guides/guide.md'}


def test_resolve_registry_docs_root_supports_meta_and_flat_registry_paths(tmp_path: Path) -> None:
    assert (
        registry_documents.resolve_registry_docs_root(tmp_path / 'docs' / '_meta' / 'registry.toml')
        == tmp_path / 'docs'
    )
    assert registry_documents.resolve_registry_docs_root(tmp_path / 'registry.toml') == tmp_path


def test_resolve_registry_document_path_preserves_docs_relative_and_repo_relative_inputs(
    tmp_path: Path,
) -> None:
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    guide = docs_root / 'guide.md'
    guide.write_text('# Guide\n', encoding='utf-8')
    registry_path = meta_dir / 'registry.toml'

    assert (
        registry_documents.resolve_registry_document_path(tmp_path, registry_path, 'guide.md')
        == guide
    )
    assert (
        registry_documents.resolve_registry_document_path(tmp_path, registry_path, 'docs/guide.md')
        == guide
    )


def test_render_registry_md_uses_current_governance_links() -> None:
    content = registry_render.render_registry_md(
        documents=[],
        domains=[{'code': 'ROOT', 'name': 'Root', 'prefixes': ['']}],
    )

    assert '[`docs/_meta/registry.toml`](../_meta/registry.toml)' in content
    assert '[`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml)' in content
    assert '[`docs/_meta/redirects.toml`](../_meta/redirects.toml)' in content
    assert 'docs/ssot' not in content


def test_render_registry_md_links_domain_examples_and_registry_paths() -> None:
    content = registry_render.render_registry_md(
        documents=[
            {
                'doc_id': 'DOC-ARCH-001',
                'path': 'architecture/README.md',
                'type': 'index',
                'status': 'active',
                'notes': '',
                'domain': 'ARCH',
            },
            {
                'doc_id': 'DOC-OPS-001',
                'path': 'operations/agentic-workspace.md',
                'type': 'spec',
                'status': 'active',
                'notes': '',
                'domain': 'OPS',
            },
        ],
        domains=[
            {'code': 'ARCH', 'name': 'Architecture', 'prefixes': ['architecture/']},
            {'code': 'OPS', 'name': 'Operations', 'prefixes': ['operations/']},
        ],
    )

    assert '[`architecture/README.md`](../architecture/README.md)' in content
    assert '[`operations/agentic-workspace.md`](agentic-workspace.md)' in content
    assert (
        '| ARCH | architecture/ | [`architecture/README.md`](../architecture/README.md) |'
        in content
    )
    assert (
        '| OPS | operations/ | [`operations/agentic-workspace.md`](agentic-workspace.md) |'
        in content
    )


def test_load_registry_md_accepts_linked_path_cells(tmp_path: Path) -> None:
    path = tmp_path / 'registry-guide.md'
    path.write_text(
        '| Doc ID | Path | Role | Status | Notes |\n| ------ | ---- | ---- | ------ | ----- |\n| DOC-ARCH-001 | [`architecture/README.md`](../architecture/README.md) | Index | Active | |'
        '\n',
        encoding='utf-8',
    )

    payload = registry_documents.load_registry_md(path)

    assert payload['architecture/README.md']['doc_id'] == 'DOC-ARCH-001'
    assert payload['architecture/README.md']['path'] == 'architecture/README.md'


def test_sync_documents_reassigns_invalid_and_mismatched_doc_ids(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    accepted_dir = docs_root / 'decisions' / 'dec' / 'accepted'
    templates_dir = docs_root / 'decisions' / 'dec' / 'templates'
    accepted_dir.mkdir(parents=True, exist_ok=True)
    templates_dir.mkdir(parents=True, exist_ok=True)
    current_doc = accepted_dir / 'dec-002-example.md'
    template_doc = templates_dir / 'dec-template.md'
    current_doc.write_text('# DEC-002 Example\n', encoding='utf-8')
    template_doc.write_text('# DEC Template\n', encoding='utf-8')

    documents = registry_documents.sync_documents(
        existing={
            'decisions/dec/README.md': {'doc_id': 'DOC-DEC-002'},
            'decisions/dec/accepted/dec-002-example.md': {'doc_id': 'DOC-ROOT-017'},
            'decisions/dec/templates/dec-template.md': {'doc_id': 'DOC-DEC-TEMPLATE'},
        },
        current_paths=[current_doc, template_doc],
        domains=[{'code': 'DEC', 'name': 'Decisions', 'prefixes': ['decisions/dec/']}],
        ssot_root=docs_root,
        prune=True,
    )

    assert documents == [
        {
            'doc_id': 'DOC-DEC-003',
            'path': 'decisions/dec/accepted/dec-002-example.md',
            'title': 'DEC-002 Example',
            'type': 'decision',
            'domain': 'DEC',
            'status': 'active',
            'owner': 'architecture-committee',
            'review_after': documents[0]['review_after'],
            'source_of_truth': True,
            'knowledge_class': 'normative',
            'authority': 'canonical',
            'render': 'sphinx',
            'portal': True,
            'notes': '',
        },
        {
            'doc_id': 'DOC-DEC-004',
            'path': 'decisions/dec/templates/dec-template.md',
            'title': 'DEC Template',
            'type': 'template',
            'domain': 'DEC',
            'status': 'active',
            'owner': 'architecture-committee',
            'review_after': documents[1]['review_after'],
            'source_of_truth': True,
            'knowledge_class': 'procedural',
            'authority': 'canonical',
            'render': 'sphinx',
            'portal': False,
            'notes': '',
        },
    ]


def test_sync_documents_preserves_doc_id_through_redirected_path_rename(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    accepted_dir = docs_root / 'decisions' / 'dec' / 'accepted'
    accepted_dir.mkdir(parents=True, exist_ok=True)
    renamed_doc = accepted_dir / 'dec-002-example.md'
    renamed_doc.write_text('# DEC-002 Example\n', encoding='utf-8')

    documents = registry_documents.sync_documents(
        existing={
            'decisions/dec/current/dec-002-example.md': {
                'doc_id': 'DOC-DEC-002',
                'owner': 'architecture-committee',
                'review_after': '2026-12-31',
                'status': 'active',
            }
        },
        current_paths=[renamed_doc],
        domains=[{'code': 'DEC', 'name': 'Decisions', 'prefixes': ['decisions/dec/']}],
        ssot_root=docs_root,
        prune=True,
        redirects=(
            {
                'from': 'decisions/dec/current/',
                'to': 'decisions/dec/accepted/',
                'match': 'prefix',
            },
        ),
    )

    assert documents == [
        {
            'doc_id': 'DOC-DEC-002',
            'path': 'decisions/dec/accepted/dec-002-example.md',
            'title': 'DEC-002 Example',
            'type': 'decision',
            'domain': 'DEC',
            'status': 'active',
            'owner': 'architecture-committee',
            'review_after': '2026-12-31',
            'source_of_truth': True,
            'knowledge_class': 'normative',
            'authority': 'canonical',
            'render': 'sphinx',
            'portal': True,
            'notes': '',
        }
    ]


def test_sync_documents_preserves_optional_relation_metadata(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    guide = docs_root / 'guides' / 'docos.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# DocOS Guide\n', encoding='utf-8')

    documents = registry_documents.sync_documents(
        existing={
            'guides/docos.md': {
                'doc_id': 'DOC-GUIDE-001',
                'subject': 'docos',
                'canonical_for': ['docos-operating-model'],
                'derived_from': ['operations/blueprint/bp-003-docos-design.md'],
                'supersedes': [],
                'evidence_refs': ['guides/reference/documentation-operating-model.md'],
            }
        },
        current_paths=[guide],
        domains=[{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}],
        ssot_root=docs_root,
        prune=True,
    )

    row = documents[0]
    assert row['subject'] == 'docos'
    assert row['canonical_for'] == ['docos-operating-model']
    assert row['derived_from'] == ['operations/blueprint/bp-003-docos-design.md']
    assert row['evidence_refs'] == ['guides/reference/documentation-operating-model.md']
    assert 'supersedes' not in row


def test_sync_documents_normalizes_declared_and_archive_statuses(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    accepted_doc = docs_root / 'decisions' / 'adr' / 'accepted' / 'adr-001-example.md'
    template_doc = docs_root / 'decisions' / 'dec' / 'templates' / 'dec-template.md'
    archive_doc = docs_root / 'planning' / 'archive' / 'ecosystem' / 'eco-001-example.md'
    superseded_doc = docs_root / 'decisions' / 'dec' / 'archive' / 'dec-002-example.md'
    accepted_doc.parent.mkdir(parents=True, exist_ok=True)
    template_doc.parent.mkdir(parents=True, exist_ok=True)
    archive_doc.parent.mkdir(parents=True, exist_ok=True)
    superseded_doc.parent.mkdir(parents=True, exist_ok=True)
    accepted_doc.write_text('# ADR Example\n- **Status**: Accepted\n', encoding='utf-8')
    template_doc.write_text(
        '# DEC Template\n- **Status**: Draft | Accepted | Superseded\n',
        encoding='utf-8',
    )
    archive_doc.write_text('# Archive Example\n- **Status**: Active\n', encoding='utf-8')
    superseded_doc.write_text('# DEC Example\n- **Status**: Superseded\n', encoding='utf-8')

    documents = registry_documents.sync_documents(
        existing={
            'decisions/adr/accepted/adr-001-example.md': {
                'doc_id': 'DOC-ADR-001',
                'status': 'stable',
            },
            'decisions/dec/templates/dec-template.md': {'doc_id': 'DOC-DEC-001'},
            'decisions/dec/archive/dec-002-example.md': {
                'doc_id': 'DOC-DEC-002',
                'status': 'stable',
            },
            'planning/archive/ecosystem/eco-001-example.md': {'doc_id': 'DOC-PLAN-001'},
        },
        current_paths=[accepted_doc, template_doc, archive_doc, superseded_doc],
        domains=[
            {'code': 'ADR', 'name': 'Architecture Decision', 'prefixes': ['decisions/adr/']},
            {'code': 'DEC', 'name': 'Decision', 'prefixes': ['decisions/dec/']},
            {'code': 'PLAN', 'name': 'Planning', 'prefixes': ['planning/']},
        ],
        ssot_root=docs_root,
        prune=True,
    )
    by_path = {item['path']: item for item in documents}

    assert by_path['decisions/adr/accepted/adr-001-example.md']['status'] == 'accepted'
    assert by_path['decisions/adr/accepted/adr-001-example.md']['source_of_truth'] is True
    assert by_path['decisions/dec/templates/dec-template.md']['status'] == 'draft'
    assert by_path['decisions/dec/templates/dec-template.md']['source_of_truth'] is False
    assert by_path['decisions/dec/archive/dec-002-example.md']['status'] == 'superseded'
    assert by_path['decisions/dec/archive/dec-002-example.md']['source_of_truth'] is False
    assert by_path['planning/archive/ecosystem/eco-001-example.md']['status'] == 'archived'
    assert by_path['planning/archive/ecosystem/eco-001-example.md']['source_of_truth'] is False


def test_sync_documents_scoped_updates_requested_docs_only(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    guides_dir = docs_root / 'guides'
    reference_dir = docs_root / 'reference'
    guides_dir.mkdir(parents=True, exist_ok=True)
    reference_dir.mkdir(parents=True, exist_ok=True)
    changed_doc = guides_dir / 'guide.md'
    unchanged_doc = reference_dir / 'index.md'
    changed_doc.write_text('# Updated Guide\n', encoding='utf-8')
    unchanged_doc.write_text('# Existing Index\n', encoding='utf-8')

    existing_index = {
        'doc_id': 'DOC-ROOT-002',
        'path': 'reference/index.md',
        'title': 'Existing Index',
        'type': 'index',
        'domain': 'ROOT',
        'status': 'active',
        'owner': 'architecture-committee',
        'review_after': '2026-12-31',
        'source_of_truth': True,
        'notes': '',
    }

    documents = registry_documents.sync_documents(
        existing={
            'guides/guide.md': {'doc_id': 'DOC-GUIDE-001'},
            'reference/index.md': existing_index,
        },
        current_paths=[changed_doc],
        domains=[
            {'code': 'ROOT', 'name': 'Root', 'prefixes': ['']},
            {'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']},
        ],
        ssot_root=docs_root,
        prune=True,
        scope_rel_paths=['guides/guide.md'],
        current_rel_paths={'guides/guide.md', 'reference/index.md'},
    )

    by_path = {item['path']: item for item in documents}
    assert by_path['guides/guide.md']['title'] == 'Updated Guide'
    assert by_path['guides/guide.md']['doc_id'] == 'DOC-GUIDE-001'
    assert by_path['reference/index.md'] == existing_index


def test_sync_documents_scoped_prunes_deleted_requested_docs(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    guides_dir = docs_root / 'guides'
    guides_dir.mkdir(parents=True, exist_ok=True)
    active_doc = guides_dir / 'active.md'
    active_doc.write_text('# Active\n', encoding='utf-8')

    active_entry = {
        'doc_id': 'DOC-GUIDE-001',
        'path': 'guides/active.md',
        'title': 'Active',
        'type': 'guide',
        'domain': 'GUIDE',
        'status': 'active',
        'owner': 'docs-maintainers',
        'review_after': '2026-12-31',
        'source_of_truth': True,
        'notes': '',
    }

    documents = registry_documents.sync_documents(
        existing={
            'guides/active.md': active_entry,
            'guides/deleted.md': {
                'doc_id': 'DOC-GUIDE-002',
                'path': 'guides/deleted.md',
                'title': 'Deleted',
                'type': 'guide',
                'domain': 'GUIDE',
                'status': 'active',
                'owner': 'docs-maintainers',
                'review_after': '2026-12-31',
                'source_of_truth': True,
                'notes': '',
            },
        },
        current_paths=[active_doc],
        domains=[{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}],
        ssot_root=docs_root,
        prune=True,
        scope_rel_paths=['guides/deleted.md'],
        current_rel_paths={'guides/active.md'},
    )

    assert documents == [active_entry]


def test_synchronize_registry_loads_taxonomy_and_redirects(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    guides_dir = docs_root / 'guides'
    meta_dir.mkdir(parents=True, exist_ok=True)
    guides_dir.mkdir(parents=True, exist_ok=True)
    guide = guides_dir / 'guide.md'
    guide.write_text('# Guide\n', encoding='utf-8')
    _write_taxonomy(meta_dir / 'taxonomy.toml', code='GUIDE', name='Guides', prefixes=['guides/'])
    write_toml_mapping(
        meta_dir / 'registry.toml',
        {
            'documents': [
                {
                    'doc_id': 'DOC-GUIDE-001',
                    'path': 'guides/old-guide.md',
                    'owner': 'docs-maintainers',
                    'review_after': '2026-12-31',
                    'status': 'active',
                }
            ]
        },
        ensure_parent=True,
    )
    write_toml_mapping(
        meta_dir / 'redirects.toml',
        {
            'redirects': [
                {
                    'from': 'guides/old-guide.md',
                    'to': 'guides/guide.md',
                    'match': 'exact',
                }
            ]
        },
        ensure_parent=True,
    )

    documents, domains = registry_sync.synchronize_registry(
        docs_root,
        [guide],
        taxonomy_path=meta_dir / 'taxonomy.toml',
        registry_path=meta_dir / 'registry.toml',
        registry_md_path=docs_root / 'operations' / 'registry-guide.md',
        redirects_path=meta_dir / 'redirects.toml',
        source='filesystem',
        prune=True,
    )

    assert domains == [{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}]
    assert documents[0]['doc_id'] == 'DOC-GUIDE-001'
    assert documents[0]['path'] == 'guides/guide.md'


def test_materialize_registry_formats_generated_registry_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    docs_root = tmp_path / 'docs'
    _write_doc(tmp_path, 'docs/README.md', '# Docs\n')
    _write_docs_taxonomy(tmp_path, code='ROOT', name='Root')

    monkeypatch.setattr(
        registry_materialize,
        'format_strict_markdown',
        lambda _path, content, *, config_dir=None: content + '\n<!-- formatted -->\n',
    )
    monkeypatch.setattr(registry_materialize, 'resolve_mdformat_config_dir', lambda _root: None)

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=False,
    )

    assert summary == _summary(document_count=1)
    content = (docs_root / 'operations' / 'registry-guide.md').read_text(encoding='utf-8')
    assert content.endswith('\n<!-- formatted -->\n')


def test_materialize_registry_preserves_existing_date_when_only_clock_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    docs_root = tmp_path / 'docs'
    _write_doc(tmp_path, 'docs/README.md', '# Docs\n')
    _write_docs_taxonomy(tmp_path, code='ROOT', name='Root')
    monkeypatch.setattr(
        registry_materialize.registry_sync_cache, 'resolve_cache_enabled', lambda: False
    )
    monkeypatch.setattr(
        registry_materialize,
        'format_strict_markdown',
        lambda _path, content, *, config_dir=None: content,
    )
    monkeypatch.setattr(registry_materialize, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(registry_render, 'utc_today_iso', lambda: '2026-05-12')

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=False,
    )

    assert summary == _summary(document_count=1)
    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=False,
    )

    assert summary == _summary(document_count=2)
    monkeypatch.setattr(registry_render, 'utc_today_iso', lambda: '2026-05-13')

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=True,
    )

    assert summary == _summary(document_count=2)
    assert 'updated = "2026-05-12"' in (docs_root / '_meta' / 'registry.toml').read_text(
        encoding='utf-8'
    )
    assert '- **Last Updated**: 2026-05-12' in (
        docs_root / 'operations' / 'registry-guide.md'
    ).read_text(encoding='utf-8')


def test_materialize_registry_scoped_sync_avoids_full_rel_path_scan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_guide_registry(tmp_path)
    captured = {}

    monkeypatch.setattr(
        registry_sync,
        'collect_paths',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('collect_paths should not run for scoped sync')
        ),
    )

    def _fake_synchronize_registry(*args: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['scope_rel_paths'] = list(kwargs['scope_rel_paths'])
        captured['current_rel_paths'] = set(kwargs['current_rel_paths'])
        return [], [{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}]

    monkeypatch.setattr(registry_sync, 'synchronize_registry', _fake_synchronize_registry)
    _patch_registry_outputs(monkeypatch, changed=False)

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=True,
        paths=[Path('docs/guides/guide.md'), Path('docs/guides/missing.md')],
    )

    assert summary == _summary()
    assert captured == {
        'scope_rel_paths': ['guides/guide.md', 'guides/missing.md'],
        'current_rel_paths': {'guides/guide.md'},
    }


def test_materialize_registry_returns_cached_summary_on_cache_hit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    docs_root, _meta_dir, guide = _write_guide_registry(tmp_path)

    registry_path = docs_root / '_meta' / 'registry.toml'
    registry_md_path = docs_root / 'operations' / 'registry-guide.md'
    cache_key = registry_materialize.registry_sync_cache.cache_key(
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source='filesystem',
        prune=True,
        scope_rel_paths=[],
    )

    _patch_registry_cache(
        monkeypatch,
        tmp_path,
        guide,
        entries={
            cache_key: {'fingerprint': 'abc', 'outputs': {'registry': '123', 'registry_md': '456'}}
        },
    )
    monkeypatch.setattr(
        registry_sync,
        'synchronize_registry',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('synchronize_registry should not run on cache hit')
        ),
    )

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=True,
    )

    assert summary == _summary(cached=True)


def test_materialize_registry_updates_cache_only_after_successful_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _docs_root, _meta_dir, guide = _write_guide_registry(tmp_path)
    saved = []

    _patch_registry_cache(monkeypatch, tmp_path, guide, saved=saved)
    monkeypatch.setattr(
        registry_sync,
        'synchronize_registry',
        lambda *args, **kwargs: (
            [],
            [{'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']}],
        ),
    )
    _patch_registry_outputs(monkeypatch, changed=True)

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=True,
    )

    assert summary['registry_changed'] is True
    assert saved == []

    _patch_registry_outputs(monkeypatch, changed=False)

    summary = registry_materialize.materialize_registry(
        tmp_path,
        prune=True,
        check=True,
    )

    assert summary == _summary()
    assert len(saved) == 1
    assert saved[0]['fingerprint'] == 'abc'
    assert saved[0]['output_fingerprints'] == {'registry': '123', 'registry_md': '456'}


def test_scaffold_registry_document_dry_run_preserves_target_and_content(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    _write_docs_taxonomy(tmp_path, prefixes=['guides/'])

    summary = registry_scaffold.scaffold_registry_document(
        tmp_path,
        request=registry_models.RegistryScaffoldRequest(
            title='Kernel Convergence',
            domain='guide',
            dry_run=True,
        ),
    )

    assert summary['dry_run'] is True
    assert summary['repo_path'] == 'docs/guides/kernel-convergence.md'
    assert summary['target_path'] == (docs_root / 'guides' / 'kernel-convergence.md').resolve()
    assert not summary['target_path'].exists()
    assert '# Kernel Convergence' in summary['content']


def test_scaffold_registry_document_writes_file_with_taxonomy_defaults(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    write_toml_mapping(
        meta_dir / 'taxonomy.toml',
        {
            'domains': [
                {
                    'code': 'GUIDE',
                    'name': 'Guides',
                    'prefixes': ['guides/'],
                    'default_owner': 'repoos',
                    'default_type': 'guide',
                }
            ]
        },
        ensure_parent=True,
    )

    summary = registry_scaffold.scaffold_registry_document(
        tmp_path,
        request=registry_models.RegistryScaffoldRequest(
            title='Kernel Convergence',
            domain='GUIDE',
        ),
    )

    target = docs_root / 'guides' / 'kernel-convergence.md'
    content = target.read_text(encoding='utf-8')

    assert summary['dry_run'] is False
    assert summary['repo_path'] == 'docs/guides/kernel-convergence.md'
    assert summary['target_path'] == target.resolve()
    assert '- **Owner**: repoos' in content
    assert '- **Doc Type**: guide' in content
