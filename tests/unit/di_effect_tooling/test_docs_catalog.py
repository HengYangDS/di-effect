"""Test DocOS catalog generation.

Responsibility: Verify catalog emission and registry compatibility for DocOS metadata.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_tooling.docs.catalog import generate_catalog

# ============================================================================
# Helpers
# ============================================================================


def _setup(tmp_path: Path) -> Path:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (tmp_path / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    reg = meta / 'registry.toml'
    reg.write_text(
        '[meta]\nversion = 1\n\n'
        '[[documents]]\npath = "docs/guide.md"\ndomain = "GUIDE"\n\n'
        '[[documents]]\npath = "docs/missing.md"\ndomain = "GUIDE"\n',
        encoding='utf-8',
    )
    col = meta / 'collections.toml'
    col.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[collection]]\nid = "start"\nlabel = "Start"\n'
        'entries = ["docs/guide.md"]\n',
        encoding='utf-8',
    )
    return tmp_path


# ============================================================================
# Tests
# ============================================================================


def test_generate_catalog_creates_file(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_catalog(root)
    assert out.is_file()
    data = json.loads(out.read_text('utf-8'))
    assert data['generated'] is True
    assert data['entry_count'] == 2


def test_catalog_entries_have_exists_flag(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_catalog(root)
    data = json.loads(out.read_text('utf-8'))
    by_path = {e['path']: e for e in data['entries']}
    assert by_path['docs/guide.md']['exists'] is True
    assert by_path['docs/missing.md']['exists'] is False


def test_catalog_includes_collections(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_catalog(root)
    data = json.loads(out.read_text('utf-8'))
    assert len(data['collections']) == 1
    assert data['collections'][0]['id'] == 'start'


def test_catalog_without_collections_file(tmp_path: Path):
    root = _setup(tmp_path)
    (root / 'docs' / '_meta' / 'collections.toml').unlink()
    out = generate_catalog(root)
    data = json.loads(out.read_text('utf-8'))
    assert data['collections'] == []


def test_catalog_docs_relative_paths(tmp_path: Path):
    """Registry paths relative to docs/ are resolved correctly."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (meta / 'registry.toml').write_text(
        '[meta]\nversion = 1\n\n'
        '[[documents]]\npath = "guide.md"\ndomain = "GUIDE"\n\n'
        '[[documents]]\npath = "missing.md"\ndomain = "GUIDE"\n',
        encoding='utf-8',
    )
    out = generate_catalog(root)
    data = json.loads(out.read_text('utf-8'))
    by_path = {e['path']: e for e in data['entries']}
    assert by_path['guide.md']['exists'] is True
    assert by_path['guide.md']['size_bytes'] > 0
    assert by_path['missing.md']['exists'] is False


def test_catalog_legacy_entries_key(tmp_path: Path):
    """Backward compat: [[entries]] key still works when [[documents]] absent."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (meta / 'registry.toml').write_text(
        '[meta]\nversion = 1\n\n[[entries]]\npath = "docs/guide.md"\nzone = "docs"\n',
        encoding='utf-8',
    )
    out = generate_catalog(root)
    data = json.loads(out.read_text('utf-8'))
    assert data['entry_count'] == 1
    assert data['entries'][0]['zone'] == 'docs'


def test_generate_catalog_writes_lf_line_endings(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_catalog(root)

    payload = out.read_bytes()

    assert b'\r\n' not in payload


def test_catalog_propagates_extended_fields(tmp_path: Path):
    """Extended registry fields are forwarded into catalog entries."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'arch.md').write_text('# Arch\n', encoding='utf-8')
    (meta / 'registry.toml').write_text(
        '[meta]\nversion = 1\n\n'
        '[[documents]]\npath = "arch.md"\ndomain = "ARCH"\n'
        'type = "spec"\n'
        'knowledge_class = "reference"\n'
        'authority = "canonical"\n'
        'render = "sphinx"\n'
        'portal = true\n',
        encoding='utf-8',
    )
    out = generate_catalog(root)
    data = json.loads(out.read_text('utf-8'))
    entry = data['entries'][0]
    assert entry['knowledge_class'] == 'reference'
    assert entry['authority'] == 'canonical'
    assert entry['render'] == 'sphinx'
    assert entry['portal'] is True
    assert entry['type'] == 'spec'


def test_catalog_uses_repo_canonical_json_escaping(tmp_path: Path):
    """Tracked JSON should match pretty-format-json unicode escaping."""
    root = tmp_path
    meta = root / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (meta / 'registry.toml').write_text(
        '[meta]\nversion = 1\n\n[[documents]]\npath = "docs/guide.md"\ndomain = "GUIDE"\n',
        encoding='utf-8',
    )
    (meta / 'collections.toml').write_text(
        '[metadata]\nversion = 1\n\n'
        '[[collection]]\nid = "start"\nlabel = "Start — Core"\n'
        'entries = ["docs/guide.md"]\n',
        encoding='utf-8',
    )

    out = generate_catalog(root)
    text = out.read_text('utf-8')

    assert '\\u2014' in text
    assert '—' not in text
