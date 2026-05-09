"""Test DocOS catalog generation.

Responsibility: Verify catalog emission and registry compatibility for DocOS metadata.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.docs.artifacts.catalog import generate_catalog
from tests._json import load_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _setup(tmp_path: Path) -> Path:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (tmp_path / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    reg = meta / 'registry.toml'
    write_toml_mapping(
        reg,
        {
            'meta': {'version': 1},
            'documents': [
                {'path': 'docs/guide.md', 'domain': 'GUIDE'},
                {'path': 'docs/missing.md', 'domain': 'GUIDE'},
            ],
        },
    )
    col = meta / 'collections.toml'
    write_toml_mapping(
        col,
        {
            'metadata': {'version': 1},
            'collection': [
                {
                    'id': 'start',
                    'label': 'Start',
                    'entries': ['docs/guide.md'],
                }
            ],
        },
    )
    return tmp_path


# ============================================================================
# Tests
# ============================================================================


def test_generate_catalog_creates_file(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_catalog(root)
    assert out.is_file()
    data = load_json_mapping_file(out)
    assert data['generated'] is True
    assert data['entry_count'] == 2


def test_catalog_entries_have_exists_flag(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_catalog(root)
    data = load_json_mapping_file(out)
    by_path = {e['path']: e for e in data['entries']}
    assert by_path['docs/guide.md']['exists'] is True
    assert by_path['docs/missing.md']['exists'] is False


def test_catalog_includes_collections(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_catalog(root)
    data = load_json_mapping_file(out)
    assert len(data['collections']) == 1
    assert data['collections'][0]['id'] == 'start'


def test_catalog_without_collections_file(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    (root / 'docs' / '_meta' / 'collections.toml').unlink()
    out = generate_catalog(root)
    data = load_json_mapping_file(out)
    assert data['collections'] == []


def test_catalog_docs_relative_paths(tmp_path: Path) -> None:
    """Registry paths relative to docs/ are resolved correctly."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    write_toml_mapping(
        meta / 'registry.toml',
        {
            'meta': {'version': 1},
            'documents': [
                {'path': 'guide.md', 'domain': 'GUIDE'},
                {'path': 'missing.md', 'domain': 'GUIDE'},
            ],
        },
    )
    out = generate_catalog(root)
    data = load_json_mapping_file(out)
    by_path = {e['path']: e for e in data['entries']}
    assert by_path['guide.md']['exists'] is True
    assert by_path['guide.md']['size_bytes'] > 0
    assert by_path['missing.md']['exists'] is False


def test_catalog_retired_entries_key(tmp_path: Path) -> None:
    """Backward compat: [[entries]] key still works when [[documents]] absent."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    write_toml_mapping(
        meta / 'registry.toml',
        {
            'meta': {'version': 1},
            'entries': [{'path': 'docs/guide.md', 'zone': 'docs'}],
        },
    )
    out = generate_catalog(root)
    data = load_json_mapping_file(out)
    assert data['entry_count'] == 1
    assert data['entries'][0]['zone'] == 'docs'


def test_generate_catalog_writes_lf_line_endings(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_catalog(root)

    payload = out.read_bytes()

    assert b'\r\n' not in payload


def test_catalog_propagates_extended_fields(tmp_path: Path) -> None:
    """Extended registry fields are forwarded into catalog entries."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'arch.md').write_text('# Arch\n', encoding='utf-8')
    write_toml_mapping(
        meta / 'registry.toml',
        {
            'meta': {'version': 1},
            'documents': [
                {
                    'path': 'arch.md',
                    'domain': 'ARCH',
                    'type': 'spec',
                    'knowledge_class': 'reference',
                    'authority': 'canonical',
                    'render': 'sphinx',
                    'portal': True,
                }
            ],
        },
    )
    out = generate_catalog(root)
    data = load_json_mapping_file(out)
    entry = data['entries'][0]
    assert entry['knowledge_class'] == 'reference'
    assert entry['authority'] == 'canonical'
    assert entry['render'] == 'sphinx'
    assert entry['portal'] is True
    assert entry['type'] == 'spec'


def test_catalog_uses_repo_canonical_json_escaping(tmp_path: Path) -> None:
    """Tracked JSON should match pretty-format-json unicode escaping."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    write_toml_mapping(
        meta / 'registry.toml',
        {
            'meta': {'version': 1},
            'documents': [{'path': 'docs/guide.md', 'domain': 'GUIDE'}],
        },
    )
    write_toml_mapping(
        meta / 'collections.toml',
        {
            'metadata': {'version': 1},
            'collection': [
                {
                    'id': 'start',
                    'label': 'Start — Core',
                    'entries': ['docs/guide.md'],
                }
            ],
        },
    )

    out = generate_catalog(root)
    text = out.read_text('utf-8')

    assert '\\u2014' in text
    assert '—' not in text
