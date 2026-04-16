"""Tests for scripts.docs.generate_ssot_views."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

from typer.testing import CliRunner

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.docs import generate_ssot_views

# ============================================================================
# Tests
# ============================================================================


def _write_taxonomy(path: Path, *, code: str, name: str, prefixes: List[str]) -> None:
    write_toml_mapping(
        path,
        {'domains': [{'code': code, 'name': name, 'prefixes': prefixes}]},
        ensure_parent=True,
    )


def test_render_registry_md_uses_current_governance_links():
    content = generate_ssot_views._render_registry_md(  # noqa: SLF001
        documents=[],
        domains=[{'code': 'ROOT', 'name': 'Root', 'prefixes': ['']}],
    )

    assert '[`docs/_meta/registry.toml`](../_meta/registry.toml)' in content
    assert '[`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml)' in content
    assert '[`docs/_meta/redirects.toml`](../_meta/redirects.toml)' in content
    assert 'docs/ssot' not in content


def test_render_registry_md_links_domain_examples_and_registry_paths():
    content = generate_ssot_views._render_registry_md(  # noqa: SLF001
        documents=[
            {
                'doc_id': 'DOC-ARCH-001',
                'path': 'architecture/README.md',
                'type': 'index',
                'status': 'active',
                'notes': '',
                'domain': 'ARCH',
            }
        ],
        domains=[{'code': 'ARCH', 'name': 'Architecture', 'prefixes': ['architecture/']}],
    )

    assert '[`architecture/README.md`](../architecture/README.md)' in content
    assert (
        '| ARCH | architecture/ | [`architecture/README.md`](../architecture/README.md) |'
        in content
    )


def test_load_registry_md_accepts_linked_path_cells(tmp_path: Path):
    path = tmp_path / 'registry-guide.md'
    path.write_text(
        '\n'.join(
            [
                '| Doc ID | Path | Role | Status | Notes |',
                '| ------ | ---- | ---- | ------ | ----- |',
                '| DOC-ARCH-001 | [`architecture/README.md`](../architecture/README.md) | Index | Active | |',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    payload = generate_ssot_views._load_registry_md(path)  # noqa: SLF001

    assert payload['architecture/README.md']['doc_id'] == 'DOC-ARCH-001'
    assert payload['architecture/README.md']['path'] == 'architecture/README.md'


def test_run_formats_generated_registry_markdown(tmp_path: Path, monkeypatch):
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    (docs_root / 'README.md').write_text('# Docs\n', encoding='utf-8')
    _write_taxonomy(meta_dir / 'taxonomy.toml', code='ROOT', name='Root', prefixes=[''])

    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        generate_ssot_views,
        'format_markdown',
        lambda _path, content, *, config_dir=None: content + '\n<!-- formatted -->\n',
    )
    monkeypatch.setattr(generate_ssot_views, 'resolve_mdformat_config_dir', lambda _root: None)

    code = generate_ssot_views._run(  # noqa: SLF001
        SimpleNamespace(
            ssot_root='docs',
            taxonomy='docs/_meta/taxonomy.toml',
            registry='docs/_meta/registry.toml',
            registry_md='docs/operations/registry-guide.md',
            source='filesystem',
            prune=True,
            check=False,
        )
    )

    assert code == 0
    content = (docs_root / 'operations' / 'registry-guide.md').read_text(encoding='utf-8')
    assert content.endswith('\n<!-- formatted -->\n')


def test_sync_documents_reassigns_invalid_and_mismatched_doc_ids(tmp_path: Path, monkeypatch):
    docs_root = tmp_path / 'docs'
    dec_root = docs_root / 'dec'
    accepted_dir = dec_root / 'accepted'
    templates_dir = dec_root / 'templates'
    accepted_dir.mkdir(parents=True, exist_ok=True)
    templates_dir.mkdir(parents=True, exist_ok=True)
    current_doc = accepted_dir / 'dec-002-example.md'
    template_doc = templates_dir / 'dec-template.md'
    current_doc.write_text('# DEC-002 Example\n', encoding='utf-8')
    template_doc.write_text('# DEC Template\n', encoding='utf-8')

    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)

    documents = generate_ssot_views._sync_documents(  # noqa: SLF001
        existing={
            'dec/README.md': {'doc_id': 'DOC-DEC-002'},
            'dec/accepted/dec-002-example.md': {'doc_id': 'DOC-ROOT-017'},
            'dec/templates/dec-template.md': {'doc_id': 'DOC-DEC-TEMPLATE'},
        },
        current_paths=[current_doc, template_doc],
        domains=[{'code': 'DEC', 'name': 'Decisions', 'prefixes': ['dec/']}],
        prune=True,
    )

    assert documents == [
        {
            'doc_id': 'DOC-DEC-003',
            'path': 'dec/accepted/dec-002-example.md',
            'title': 'DEC-002 Example',
            'type': 'spec',
            'domain': 'DEC',
            'status': 'active',
            'owner': 'architecture-committee',
            'review_after': documents[0]['review_after'],
            'source_of_truth': True,
            'notes': '',
        },
        {
            'doc_id': 'DOC-DEC-004',
            'path': 'dec/templates/dec-template.md',
            'title': 'DEC Template',
            'type': 'template',
            'domain': 'DEC',
            'status': 'active',
            'owner': 'architecture-committee',
            'review_after': documents[1]['review_after'],
            'source_of_truth': True,
            'notes': '',
        },
    ]


def test_sync_documents_preserves_doc_id_through_redirected_path_rename(
    tmp_path: Path, monkeypatch
):
    docs_root = tmp_path / 'docs'
    dec_root = docs_root / 'dec'
    accepted_dir = dec_root / 'accepted'
    accepted_dir.mkdir(parents=True, exist_ok=True)
    renamed_doc = accepted_dir / 'dec-002-example.md'
    renamed_doc.write_text('# DEC-002 Example\n', encoding='utf-8')

    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)

    documents = generate_ssot_views._sync_documents(  # noqa: SLF001
        existing={
            'dec/current/dec-002-example.md': {
                'doc_id': 'DOC-DEC-002',
                'owner': 'architecture-committee',
                'review_after': '2026-12-31',
                'status': 'active',
            }
        },
        current_paths=[renamed_doc],
        domains=[{'code': 'DEC', 'name': 'Decisions', 'prefixes': ['dec/']}],
        prune=True,
        redirects=(
            {
                'from': 'dec/current/',
                'to': 'dec/accepted/',
                'match': 'prefix',
            },
        ),
    )

    assert documents == [
        {
            'doc_id': 'DOC-DEC-002',
            'path': 'dec/accepted/dec-002-example.md',
            'title': 'DEC-002 Example',
            'type': 'spec',
            'domain': 'DEC',
            'status': 'active',
            'owner': 'architecture-committee',
            'review_after': '2026-12-31',
            'source_of_truth': True,
            'notes': '',
        }
    ]


def test_sync_documents_scoped_updates_requested_docs_only(tmp_path: Path, monkeypatch):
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
    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)

    documents = generate_ssot_views._sync_documents(  # noqa: SLF001
        existing={
            'guides/guide.md': {'doc_id': 'DOC-GUIDE-001'},
            'reference/index.md': existing_index,
        },
        current_paths=[changed_doc],
        domains=[
            {'code': 'ROOT', 'name': 'Root', 'prefixes': ['']},
            {'code': 'GUIDE', 'name': 'Guides', 'prefixes': ['guides/']},
        ],
        prune=True,
        scope_rel_paths=['guides/guide.md'],
        current_rel_paths={'guides/guide.md', 'reference/index.md'},
    )

    by_path = {item['path']: item for item in documents}
    assert by_path['guides/guide.md']['title'] == 'Updated Guide'
    assert by_path['guides/guide.md']['doc_id'] == 'DOC-GUIDE-001'
    assert by_path['reference/index.md'] == existing_index


def test_sync_documents_scoped_prunes_deleted_requested_docs(tmp_path: Path, monkeypatch):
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
    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)

    documents = generate_ssot_views._sync_documents(  # noqa: SLF001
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
        prune=True,
        scope_rel_paths=['guides/deleted.md'],
        current_rel_paths={'guides/active.md'},
    )

    assert documents == [active_entry]


def test_collect_existing_scope_rel_paths_only_checks_requested_docs(tmp_path: Path):
    docs_root = tmp_path / 'docs'
    guides_dir = docs_root / 'guides'
    guides_dir.mkdir(parents=True, exist_ok=True)
    (guides_dir / 'guide.md').write_text('# Guide\n', encoding='utf-8')

    result = generate_ssot_views._collect_existing_scope_rel_paths(  # noqa: SLF001
        docs_root,
        ['guides/guide.md', 'guides/missing.md'],
    )

    assert result == {'guides/guide.md'}


def test_run_scoped_sync_avoids_full_rel_path_scan(monkeypatch, tmp_path: Path):
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    guides_dir = docs_root / 'guides'
    meta_dir.mkdir(parents=True, exist_ok=True)
    guides_dir.mkdir(parents=True, exist_ok=True)
    guide = guides_dir / 'guide.md'
    guide.write_text('# Guide\n', encoding='utf-8')
    _write_taxonomy(meta_dir / 'taxonomy.toml', code='GUIDE', name='Guides', prefixes=['guides/'])
    captured = {}

    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(generate_ssot_views, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(generate_ssot_views, 'load_redirect_entries', lambda _path: [])
    monkeypatch.setattr(
        generate_ssot_views,
        '_collect_rel_paths',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_collect_rel_paths should not run for scoped sync')
        ),
    )

    def _fake_sync_documents(*args, **kwargs):  # noqa: ANN001
        captured['scope_rel_paths'] = list(kwargs['scope_rel_paths'])
        captured['current_rel_paths'] = set(kwargs['current_rel_paths'])
        return []

    monkeypatch.setattr(generate_ssot_views, '_sync_documents', _fake_sync_documents)
    monkeypatch.setattr(generate_ssot_views, '_render_registry_toml', lambda *args, **kwargs: '')
    monkeypatch.setattr(generate_ssot_views, '_render_registry_md', lambda *args, **kwargs: '')
    monkeypatch.setattr(
        generate_ssot_views,
        'format_markdown',
        lambda _path, content, *, config_dir=None: content,
    )
    monkeypatch.setattr(generate_ssot_views, '_write_or_check', lambda *args, **kwargs: False)

    code = generate_ssot_views._run(  # noqa: SLF001
        SimpleNamespace(
            ssot_root='docs',
            taxonomy='docs/_meta/taxonomy.toml',
            registry='docs/_meta/registry.toml',
            registry_md='docs/operations/registry-guide.md',
            redirects='docs/_meta/redirects.toml',
            source='filesystem',
            prune=True,
            check=True,
            paths=[Path('docs/guides/guide.md'), Path('docs/guides/missing.md')],
        )
    )

    assert code == 0
    assert captured == {
        'scope_rel_paths': ['guides/guide.md', 'guides/missing.md'],
        'current_rel_paths': {'guides/guide.md'},
    }


def test_run_check_skips_on_cache_hit(monkeypatch, tmp_path: Path):
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    guides_dir = docs_root / 'guides'
    meta_dir.mkdir(parents=True, exist_ok=True)
    guides_dir.mkdir(parents=True, exist_ok=True)
    guide = guides_dir / 'guide.md'
    guide.write_text('# Guide\n', encoding='utf-8')
    _write_taxonomy(meta_dir / 'taxonomy.toml', code='GUIDE', name='Guides', prefixes=['guides/'])
    messages = []

    registry_path = docs_root / '_meta' / 'registry.toml'
    registry_md_path = docs_root / 'operations' / 'registry-guide.md'
    cache_key = generate_ssot_views.registry_sync_cache.cache_key(
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source='filesystem',
        prune=True,
        scope_rel_paths=[],
    )

    monkeypatch.setenv(generate_ssot_views.registry_sync_cache.DOC_REGISTRY_SYNC_CACHE_ENV, '1')
    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(generate_ssot_views, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(generate_ssot_views, '_collect_paths', lambda _root: [guide])
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'compute_output_fingerprints',
        lambda _paths: {'registry': '123', 'registry_md': '456'},
    )
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'load_entries',
        lambda *args, **kwargs: {
            cache_key: {
                'fingerprint': 'abc',
                'outputs': {'registry': '123', 'registry_md': '456'},
            }
        },
    )
    monkeypatch.setattr(
        generate_ssot_views,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        generate_ssot_views,
        '_sync_documents',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_sync_documents should not run on cache hit')
        ),
    )

    code = generate_ssot_views._run(  # noqa: SLF001
        SimpleNamespace(
            ssot_root='docs',
            taxonomy='docs/_meta/taxonomy.toml',
            registry='docs/_meta/registry.toml',
            registry_md='docs/operations/registry-guide.md',
            redirects='docs/_meta/redirects.toml',
            source='filesystem',
            prune=True,
            check=True,
            paths=[],
        )
    )

    assert code == 0
    assert messages == ['DocOS registry sync skipped: cache hit.']


def test_run_check_only_saves_cache_after_success(monkeypatch, tmp_path: Path):
    docs_root = tmp_path / 'docs'
    meta_dir = docs_root / '_meta'
    guides_dir = docs_root / 'guides'
    meta_dir.mkdir(parents=True, exist_ok=True)
    guides_dir.mkdir(parents=True, exist_ok=True)
    guide = guides_dir / 'guide.md'
    guide.write_text('# Guide\n', encoding='utf-8')
    _write_taxonomy(meta_dir / 'taxonomy.toml', code='GUIDE', name='Guides', prefixes=['guides/'])
    saved = []

    monkeypatch.setenv(generate_ssot_views.registry_sync_cache.DOC_REGISTRY_SYNC_CACHE_ENV, '1')
    monkeypatch.setattr(generate_ssot_views, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(generate_ssot_views, 'resolve_mdformat_config_dir', lambda _root: None)
    monkeypatch.setattr(generate_ssot_views, '_collect_paths', lambda _root: [guide])
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'compute_output_fingerprints',
        lambda _paths: {'registry': '123', 'registry_md': '456'},
    )
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'load_entries',
        lambda *args, **kwargs: {},
    )
    monkeypatch.setattr(
        generate_ssot_views.registry_sync_cache,
        'update_cache',
        lambda *args, **kwargs: saved.append(kwargs),
    )
    monkeypatch.setattr(generate_ssot_views, 'load_redirect_entries', lambda _path: [])
    monkeypatch.setattr(generate_ssot_views, '_load_existing_registry', lambda _path: {})
    monkeypatch.setattr(generate_ssot_views, '_sync_documents', lambda *args, **kwargs: [])
    monkeypatch.setattr(generate_ssot_views, '_render_registry_toml', lambda *args, **kwargs: '')
    monkeypatch.setattr(generate_ssot_views, '_render_registry_md', lambda *args, **kwargs: '')
    monkeypatch.setattr(
        generate_ssot_views,
        'format_markdown',
        lambda _path, content, *, config_dir=None: content,
    )
    monkeypatch.setattr(generate_ssot_views, '_write_or_check', lambda *args, **kwargs: True)

    code = generate_ssot_views._run(  # noqa: SLF001
        SimpleNamespace(
            ssot_root='docs',
            taxonomy='docs/_meta/taxonomy.toml',
            registry='docs/_meta/registry.toml',
            registry_md='docs/operations/registry-guide.md',
            redirects='docs/_meta/redirects.toml',
            source='filesystem',
            prune=True,
            check=True,
            paths=[],
        )
    )

    assert code == 1
    assert saved == []

    monkeypatch.setattr(generate_ssot_views, '_write_or_check', lambda *args, **kwargs: False)

    code = generate_ssot_views._run(  # noqa: SLF001
        SimpleNamespace(
            ssot_root='docs',
            taxonomy='docs/_meta/taxonomy.toml',
            registry='docs/_meta/registry.toml',
            registry_md='docs/operations/registry-guide.md',
            redirects='docs/_meta/redirects.toml',
            source='filesystem',
            prune=True,
            check=True,
            paths=[],
        )
    )

    assert code == 0
    assert len(saved) == 1
    assert saved[0]['fingerprint'] == 'abc'
    assert saved[0]['output_fingerprints'] == {'registry': '123', 'registry_md': '456'}


def test_cli_defaults_to_filesystem_source(monkeypatch):
    captured = {}

    def _fake_run(args):
        captured['source'] = args.source
        return 0

    monkeypatch.setattr(generate_ssot_views, '_run', _fake_run)
    monkeypatch.setattr(
        generate_ssot_views, 'prepare_cli_args', lambda _ctx, **kwargs: SimpleNamespace(**kwargs)
    )

    result = CliRunner().invoke(generate_ssot_views.app, [])

    assert result.exit_code == 0
    assert captured['source'] == 'filesystem'
