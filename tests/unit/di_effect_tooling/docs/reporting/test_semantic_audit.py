"""Tests for DocOS semantic-audit report generation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.docos.reporting.semantic_audit as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Private Helpers
# ============================================================================


def _write_doc(root: Path, rel_path: str) -> None:
    path = root / 'docs' / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Doc\n\n- **Last Updated**: 2026-06-01\n', encoding='utf-8')


def _write_registry(root: Path, rows: list[dict[str, object]]) -> None:
    path = root / module.DEFAULT_REGISTRY
    path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(path, {'documents': rows})


# ============================================================================
# Tests
# ============================================================================


def test_build_semantic_audit_payload_composes_existing_fact_sources(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_doc(tmp_path, 'a.md')
    _write_doc(tmp_path, 'b.md')
    _write_registry(
        tmp_path,
        [
            {
                'doc_id': 'DOC-TEST-001',
                'path': 'a.md',
                'title': 'A',
                'type': 'guide',
                'domain': 'GUIDE',
                'status': 'active',
                'owner': 'docs',
                'authority': 'canonical',
                'canonical_for': ['docos-a'],
            },
            {
                'doc_id': 'DOC-TEST-001',
                'path': 'b.md',
                'title': 'B',
                'type': 'guide',
                'domain': 'GUIDE',
                'status': 'active',
                'owner': 'docs',
                'authority': 'canonical',
            },
        ],
    )
    monkeypatch.setattr(module, 'validate_registry', lambda *_args, **_kwargs: ['registry bad'])
    monkeypatch.setattr(
        module,
        'check_relation_integrity',
        lambda *_args, **_kwargs: ['relation bad'],
    )
    monkeypatch.setattr(
        module,
        'collect_freshness_report_rows',
        lambda *_args, **_kwargs: [{'path': 'docs/a.md', 'issue': 'stale age'}],
    )

    payload = module.build_semantic_audit_payload(tmp_path)

    assert payload['authority'] == 'derived_view'
    assert payload['summary']['registry_documents'] == 2
    assert payload['summary']['registry_issue_count'] == 1
    assert payload['summary']['relation_issue_count'] == 1
    assert payload['summary']['freshness_candidate_count'] == 1
    assert payload['summary']['uniqueness_issue_count'] == 1
    assert payload['findings']['uniqueness'] == [
        {'kind': 'duplicate_doc_id', 'value': 'DOC-TEST-001', 'count': 2}
    ]


def test_build_semantic_audit_payload_flags_derived_source_of_truth(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_doc(tmp_path, '_generated/decision-graph.md')
    _write_registry(
        tmp_path,
        [
            {
                'doc_id': 'DOC-TEST-001',
                'path': '_generated/decision-graph.md',
                'title': 'Decision Graph',
                'type': 'spec',
                'domain': 'ROOT',
                'status': 'active',
                'owner': 'docs',
                'source_of_truth': True,
                'authority': 'derived',
            },
        ],
    )
    monkeypatch.setattr(module, 'validate_registry', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, 'check_relation_integrity', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, 'collect_freshness_report_rows', lambda *_args, **_kwargs: [])

    payload = module.build_semantic_audit_payload(tmp_path)

    assert payload['summary']['authority_issue_count'] == 1
    assert payload['findings']['authority'] == [
        {
            'kind': 'derived_source_of_truth',
            'path': '_generated/decision-graph.md',
            'claim': 'source_of_truth=true',
            'authority': 'derived',
        }
    ]
    assert module.semantic_audit_issues(payload) == [
        'authority: derived_source_of_truth: _generated/decision-graph.md'
    ]


def test_render_semantic_audit_markdown_names_derived_authority() -> None:
    payload = {
        'summary': {'registry_documents': 1, 'relation_issue_count': 0},
        'source_surfaces': ['docs/_meta/registry.toml'],
        'findings': {
            'registry': [],
            'relation': [],
            'ledger': [],
            'freshness': [],
            'uniqueness': [],
        },
    }

    rendered = module.render_semantic_audit_markdown(payload)

    assert 'Authority: Derived view.' in rendered
    assert '`docs/_meta/registry.toml`' in rendered
    assert 'No actionable semantic audit findings.' in rendered


def test_generate_semantic_audit_report_writes_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_semantic_audit_payload',
        lambda *_args, **_kwargs: {
            'summary': {'registry_documents': 0},
            'source_surfaces': [],
            'findings': {
                'registry': [],
                'relation': [],
                'ledger': [],
                'freshness': [],
                'uniqueness': [],
            },
        },
    )
    output = Path('var/reports/docos/semantic-audit.md')

    payload = module.generate_semantic_audit_report(tmp_path, output_path=output)

    assert payload['summary']['registry_documents'] == 0
    assert (tmp_path / output).read_text(encoding='utf-8').startswith('# DocOS Semantic Audit')
