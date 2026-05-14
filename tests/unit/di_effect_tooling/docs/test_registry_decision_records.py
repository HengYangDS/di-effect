"""Tests for registry behavior specific to ADR and DEC records."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.docos.registry.documents as registry_documents
import di_effect_tooling.docs.docos.registry.render as registry_render

# ============================================================================
# Tests
# ============================================================================


def test_render_registry_md_displays_decision_role_by_domain() -> None:
    content = registry_render.render_registry_md(
        documents=[
            {
                'doc_id': 'DOC-ADR-001',
                'path': 'adr/accepted/adr-001-example.md',
                'type': 'decision',
                'status': 'accepted',
                'notes': '',
                'domain': 'ADR',
            },
            {
                'doc_id': 'DOC-DEC-001',
                'path': 'dec/accepted/dec-001-example.md',
                'type': 'decision',
                'status': 'accepted',
                'notes': '',
                'domain': 'DEC',
            },
        ],
        domains=[
            {'code': 'ADR', 'name': 'Architecture Decisions', 'prefixes': ['adr/']},
            {'code': 'DEC', 'name': 'Process Decisions', 'prefixes': ['dec/']},
        ],
    )

    assert (
        '| DOC-ADR-001 | [`adr/accepted/adr-001-example.md`](../adr/accepted/adr-001-example.md) | ADR | Accepted |  |'
        in content
    )
    assert (
        '| DOC-DEC-001 | [`dec/accepted/dec-001-example.md`](../dec/accepted/dec-001-example.md) | DEC | Accepted |  |'
        in content
    )


def test_sync_documents_reclassifies_adr_and_dec_primary_records_as_decisions(
    tmp_path: Path,
) -> None:
    docs_root = tmp_path / 'docs'
    adr_doc = docs_root / 'adr' / 'accepted' / 'adr-001-example.md'
    dec_doc = docs_root / 'dec' / 'archive' / 'dec-002-example.md'
    adr_doc.parent.mkdir(parents=True, exist_ok=True)
    dec_doc.parent.mkdir(parents=True, exist_ok=True)
    adr_doc.write_text('# ADR-001: Example\n', encoding='utf-8')
    dec_doc.write_text('# DEC-002: Example\n- **Status**: Superseded\n', encoding='utf-8')

    documents = registry_documents.sync_documents(
        existing={
            'adr/accepted/adr-001-example.md': {
                'doc_id': 'DOC-ADR-001',
                'type': 'spec',
            },
            'dec/archive/dec-002-example.md': {
                'doc_id': 'DOC-DEC-002',
                'type': 'spec',
            },
        },
        current_paths=[adr_doc, dec_doc],
        domains=[
            {'code': 'ADR', 'name': 'Architecture Decision', 'prefixes': ['adr/']},
            {'code': 'DEC', 'name': 'Decision', 'prefixes': ['dec/']},
        ],
        ssot_root=docs_root,
        prune=True,
    )
    by_path = {item['path']: item for item in documents}

    assert by_path['adr/accepted/adr-001-example.md']['type'] == 'decision'
    assert by_path['dec/archive/dec-002-example.md']['type'] == 'decision'


def test_sync_documents_reads_decision_record_body_status_before_docos_status(
    tmp_path: Path,
) -> None:
    docs_root = tmp_path / 'docs'
    adr_doc = docs_root / 'adr' / 'accepted' / 'adr-001-example.md'
    adr_doc.parent.mkdir(parents=True, exist_ok=True)
    adr_doc.write_text(
        '\n'.join(
            [
                '---',
                'Status: stable',
                'Date: 2026-04-14',
                '---',
                '',
                '# ADR-001: Example',
                '',
                '- **Status**: Accepted',
                '',
            ]
        ),
        encoding='utf-8',
    )

    documents = registry_documents.sync_documents(
        existing={'adr/accepted/adr-001-example.md': {'doc_id': 'DOC-ADR-001'}},
        current_paths=[adr_doc],
        domains=[{'code': 'ADR', 'name': 'Architecture Decision', 'prefixes': ['adr/']}],
        ssot_root=docs_root,
        prune=True,
    )

    assert documents[0]['status'] == 'accepted'
