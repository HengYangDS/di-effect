"""Test DocOS fact-ledger generation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.docs.artifacts.fact_ledger import generate_fact_ledger
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_generate_fact_ledger_records_entries_and_relations(tmp_path: Path) -> None:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (tmp_path / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (tmp_path / 'docs' / 'source.md').write_text('# Source\n', encoding='utf-8')
    write_toml_mapping(
        meta / 'registry.toml',
        {
            'documents': [
                {
                    'doc_id': 'DOC-GUIDE-001',
                    'path': 'guide.md',
                    'title': 'Guide',
                    'type': 'guide',
                    'domain': 'GUIDE',
                    'status': 'active',
                    'authority': 'canonical',
                    'knowledge_class': 'procedural',
                    'subject': 'docos',
                    'canonical_for': ['docos'],
                    'derived_from': ['source.md'],
                    'evidence_refs': ['missing.md'],
                },
                {
                    'doc_id': 'DOC-GUIDE-002',
                    'path': 'source.md',
                    'title': 'Source',
                    'type': 'spec',
                    'domain': 'GUIDE',
                    'status': 'active',
                    'authority': 'canonical',
                    'canonical_for': ['docos'],
                },
            ],
        },
    )

    out = generate_fact_ledger(tmp_path)
    data = load_json_mapping_file(out)

    assert data['generated'] is True
    assert data['entry_count'] == 2
    assert data['summary']['relation_edge_count'] == 2
    assert data['summary']['duplicate_canonical_subject_count'] == 1
    by_path = {entry['path']: entry for entry in data['entries']}
    assert by_path['guide.md']['exists'] is True
    assert by_path['guide.md']['outbound_relation_count'] == 2
    assert by_path['source.md']['inbound_relation_count'] == 1
    issues = data['issues']
    assert {
        'kind': 'unregistered_relation_target',
        'source': 'guide.md',
        'relation': 'evidence_refs',
        'target': 'missing.md',
    } in issues
    assert {
        'kind': 'duplicate_canonical_subject',
        'subject': 'docos',
        'owners': ['guide.md', 'source.md'],
    } in issues


def test_generate_fact_ledger_writes_lf_line_endings(tmp_path: Path) -> None:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    write_toml_mapping(meta / 'registry.toml', {'documents': []})

    out = generate_fact_ledger(tmp_path)

    assert b'\r\n' not in out.read_bytes()
