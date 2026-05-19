"""Tests for generated ADR/DEC index and dependency-map artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

import pytest

import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as module
import di_effect_tooling.docs.quality.decisions.decision_automation.graph as graph_module
import di_effect_tooling.docs.quality.decisions.decision_automation.projections.coverage as coverage_module
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.decisions.decision_automation.models import DecisionRecord
from tests._decision_registry_support import seed_decision_family_registry
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _seed_registry(tmp_path: Path) -> None:
    seed_decision_family_registry(tmp_path)


# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _record(record_id: str, title: str, *, status: str, reference: str = '') -> str:
    lower_status = status.lower()
    slug = title.lower()
    return '\n'.join(
        [
            '---',
            f'id: {record_id}-{slug}',
            'kind: {}'.format(record_id.split('-', 1)[0]),
            f'status: {lower_status}',
            'owner: architecture-committee',
            'date: 2026-05-12',
            'decision_version: 1.0',
            'decision_changed: 2026-05-12',
            'record_reviewed: 2026-05-13',
            f'summary: {title}',
            'supersedes:',
            'superseded_by:',
            'links:',
            '---',
            '',
            f'# {record_id}: {title}',
            '',
            f'- **Status**: {status}',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Record Review Date**: 2026-05-13',
            '',
            reference,
            '',
        ]
    )


def _seed_family(root: Path, prefix: str, readme_tail: str, map_head: str, map_tail: str) -> None:
    lower = prefix.lower()
    base = root / 'docs' / lower
    _write(
        base / 'accepted' / f'{lower}-001-alpha.md',
        _record(
            f'{prefix}-001',
            'Alpha',
            status='Accepted',
            reference=f'See {prefix}-002.',
        ),
    )
    _write(
        base / 'archive' / f'{lower}-002-beta.md',
        _record(f'{prefix}-002', 'Beta', status='Superseded'),
    )
    _write(
        base / 'README.md',
        '\n'.join([f'# {prefix} Records', '', '## Canonical Index', '', readme_tail]),
    )
    _write(
        base / f'{lower}-index.md',
        '\n'.join(
            [
                f'# {prefix} Index',
                '',
                '## Index',
                '',
                'stale',
                '',
                '---',
                '',
                '## Reading Order',
            ]
        ),
    )
    _write(
        base / f'{lower}-dependency-map.md',
        '\n'.join([map_head, '', 'stale', '', map_tail]),
    )


def _seed_artifact_tree(root: Path) -> None:
    _seed_family(root, 'ADR', '---\n\n## How to Read', 'By ADR:', '[ref-1]: target.md')
    _seed_family(
        root, 'DEC', '---\n\n## Boundary', '## Reference Map', '---\n\n## Maintenance Notes'
    )
    _write(
        root / 'docs' / '_meta' / 'registry.toml',
        '\n'.join(
            [
                '[[documents]]',
                'path = "adr/accepted/adr-001-alpha.md"',
                'type = "decision"',
                '',
                '[[documents]]',
                'path = "dec/accepted/dec-001-alpha.md"',
                'type = "decision"',
            ]
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_artifacts_update_rewrites_indexes_and_maps(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_artifact_tree(tmp_path)
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(update_derived=True))

    assert exit_code == 0
    assert_check_success(
        messages,
        'Decision artifacts',
        detail=(
            '10 derived artifact(s) updated; precheck: changelog=1, coverage-matrix=1, '
            'dependency-map=2, family-summary=2, graph=1, index=2, manifest=1'
        ),
    )
    adr_readme = (tmp_path / 'docs' / 'adr' / 'README.md').read_text(encoding='utf-8')
    adr_index = (tmp_path / 'docs' / 'adr' / 'adr-index.md').read_text(encoding='utf-8')
    dec_map = (tmp_path / 'docs' / 'dec' / 'dec-dependency-map.md').read_text(encoding='utf-8')
    changelog = (tmp_path / 'docs' / '_generated' / 'decision-changelog.md').read_text(
        encoding='utf-8'
    )
    graph = (tmp_path / 'docs' / '_generated' / 'decision-graph.md').read_text(encoding='utf-8')
    coverage = (tmp_path / 'docs' / '_generated' / 'decision-coverage-matrix.md').read_text(
        encoding='utf-8'
    )
    manifest_path = tmp_path / 'docs' / '_meta' / 'decision_record_manifest.json'
    manifest = manifest_path.read_text(encoding='utf-8')
    manifest_payload = load_json_mapping_file(manifest_path)
    assert '<!-- decision-family-summary:begin -->' in adr_readme
    assert '[adr-index.md](adr-index.md)' in adr_readme
    assert '[decision-changelog.md](../_generated/decision-changelog.md)' in adr_readme
    assert '[decision_record_manifest.json](../_meta/decision_record_manifest.json)' in adr_readme
    assert (
        'Architecture authority; accepted=1, superseded=1, latest_change=2026-05-12' in adr_readme
    )
    assert '## Index\n\n<!-- decision-record-index:begin -->' in adr_index
    assert '[ADR-001](accepted/adr-001-alpha.md)' in adr_index
    assert 'Alpha | Architecture authority | 1.0     | 2026-05-12 | 2026-05-13' in adr_index
    assert '[ADR-002](archive/adr-002-beta.md)' in adr_index
    assert 'Beta  | Architecture authority | 1.0     | 2026-05-12 | 2026-05-13' in adr_index
    assert '## Reference Map\n\n<!-- decision-dependency-map:begin -->' in dec_map
    assert '[DEC-001](accepted/dec-001-alpha.md) | DEC-002' in dec_map
    assert 'Tooling and process authority coordinates' in dec_map
    assert '# Decision Changelog' in changelog
    assert 'ADR/DEC semantic ledger events with impact text' in changelog
    assert '# Decision Coverage Matrix' in coverage
    assert 'Evidence Types' in coverage
    assert 'Graph Edge Types' in coverage
    assert '# Decision Knowledge Graph' in graph
    assert '## Review Lenses' in graph
    assert '### Authority Lens' in graph
    assert '### Package Lens' in graph
    assert '### Process Surface Lens' in graph
    assert '### Supersession Lens' in graph
    assert '## Edge Audit' in graph
    assert 'decision-reference' in graph
    assert 'registry' in graph
    assert '[ADR-001](../adr/accepted/adr-001-alpha.md)' in graph
    assert '"manifest_path": "docs/_meta/decision_record_manifest.json"' in manifest
    assert '"id": "ADR-001"' in manifest
    assert '"family": "adr"' in manifest
    families_payload = cast(list[dict[str, object]], manifest_payload['families'])
    families = {str(row['prefix']): row for row in families_payload}
    assert families['ADR']['template_root'] == 'docs/adr/templates'
    assert families['ADR']['authority_surface'] == 'Architecture authority'
    assert families['ADR']['index_replace_after'] == '## Index\n'
    assert families['ADR']['dependency_map_insert_before'] == '[ref-1]:'
    assert families['DEC']['template_root'] == 'docs/dec/templates'
    assert families['DEC']['authority_surface'] == 'Tooling and process authority'
    assert families['DEC']['forbidden_fields'] == ['Priority', 'Constraints']
    assert families['DEC']['cross_family_reference_roles'] == [
        'constrains',
        'depends-on',
        'governs',
        'implements',
        'references',
        'supersedes',
    ]


def test_decision_artifacts_use_frontmatter_as_machine_truth(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_family(tmp_path, 'ADR', '---\n\n## How to Read', 'By ADR:', '[ref-1]: target.md')
    lower = 'dec'
    base = tmp_path / 'docs' / lower
    _write(
        base / 'accepted' / 'dec-001-alpha.md',
        _record('DEC-001', 'Alpha', status='Accepted').replace(
            '- **Decision Version**: 1.0',
            '- **Decision Version**: 9.9',
        ),
    )
    _write(
        base / 'README.md',
        '\n'.join(['# DEC Records', '', '---', '', '## Boundary']),
    )
    _write(
        base / 'dec-index.md',
        '\n'.join(['# DEC Index', '', '## Index', '', 'stale', '', '---', '', '## Reading Order']),
    )
    _write(
        base / 'dec-dependency-map.md',
        '\n'.join(['## Reference Map', '', 'stale', '', '---', '', '## Maintenance Notes']),
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(update_derived=True))

    assert exit_code == 0
    dec_index = (tmp_path / 'docs' / 'dec' / 'dec-index.md').read_text(encoding='utf-8')
    assert (
        '[DEC-001](accepted/dec-001-alpha.md) | Alpha | Tooling and process authority | 1.0'
        in dec_index
    )
    assert '9.9' not in dec_index


def test_decision_artifacts_check_reports_stale_generated_blocks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_artifact_tree(tmp_path)
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(update_derived=False))

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision artifacts')
    assert 'docs/adr/adr-index.md: generated decision index is out of date' in report
    assert 'docs/dec/dec-dependency-map.md: generated dependency map is out of date' in report
    assert (
        'docs/_generated/decision-changelog.md: generated decision changelog is out of date'
        in report
    )
    assert (
        'docs/_generated/decision-coverage-matrix.md: generated decision coverage matrix is out of date'
        in report
    )
    assert 'docs/_generated/decision-graph.md: generated decision graph is out of date' in report
    assert (
        'docs/_meta/decision_record_manifest.json: generated decision manifest is out of date'
        in report
    )


def test_decision_artifacts_validate_family_registry_schema(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_artifact_tree(tmp_path)
    registry_path = tmp_path / 'docs' / '_meta' / 'decision_families.toml'
    registry_text = read_text(registry_path, encoding='utf-8')
    write_toml_text_file(
        registry_path,
        registry_text.replace('schema_version = 1', 'schema_version = 2', 1),
        encoding='utf-8',
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(update_derived=False))

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision artifacts')
    assert (
        'docs/_meta/decision_families.toml: schema violation: $.schema_version: expected constant 1'
        in report
    )


def test_decision_artifacts_validate_generated_manifest_schema(tmp_path: Path) -> None:
    _seed_artifact_tree(tmp_path)
    _write(
        tmp_path / 'resources' / 'schema' / 'docos' / 'decision-record-manifest.schema.json',
        '\n'.join(
            [
                '{',
                '  "properties": {',
                '    "manifest_path": {',
                '      "const": "docs/_meta/wrong_manifest.json"',
                '    }',
                '  },',
                '  "required": ["manifest_path"],',
                '  "type": "object"',
                '}',
                '',
            ]
        ),
    )

    _updates, findings = module.plan_decision_artifact_updates(root=tmp_path)

    expected = (
        'docs/_meta/decision_record_manifest.json: schema violation: $.manifest_path: '
        "expected constant 'docs/_meta/wrong_manifest.json'"
    )
    assert expected in findings


def test_decision_coverage_marks_missing_graph_edges_for_review(tmp_path: Path) -> None:
    record_path = tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-alpha.md'
    record_text = '\n'.join(
        [
            _record('ADR-001', 'Alpha', status='Accepted'),
            '## Decision',
            '',
            'Alpha ruling.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence              |',
            '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | --------------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Decision](#decision) |',
            '',
        ]
    )
    row = coverage_module.decision_coverage_rows(
        tmp_path,
        [
            DecisionRecord(
                record_id='ADR-001',
                title='Alpha',
                status='Accepted',
                decision_version='1.0',
                decision_changed='2026-05-12',
                record_reviewed='2026-05-13',
                path=record_path,
                text=record_text,
                scope='Architecture authority',
                supersedes='',
                superseded_by='',
            )
        ],
        [],
    )[0]

    assert row.edge_types == '-'
    assert row.coverage == 'review'


def test_decision_graph_uses_ledger_evidence_cells_for_evidence_paths(tmp_path: Path) -> None:
    record_path = tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-alpha.md'
    record_text = '\n'.join(
        [
            _record('ADR-001', 'Alpha', status='Accepted'),
            '## Decision',
            '',
            'Alpha ruling.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta                                      | Impact                                                         | Evidence                         |',
            '| ------- | ---------- | ------------ | ---------------------------------------------------- | -------------------------------------------------------------- | -------------------------------- |',
            '| 1.1     | 2026-05-13 | Clarified    | Rename historical [`old`](packages/missing/path.py) | Narrows interpretation without expanding decision authority.   | [Proof](docs/proof/current.md)   |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling                                      | Establishes initial decision authority for the declared scope. | [Decision](#decision)            |',
            '',
        ]
    )

    edges = graph_module.decision_graph_edges(
        tmp_path,
        [
            graph_module.DecisionGraphRecord(
                record_id='ADR-001',
                status='Accepted',
                decision_changed='2026-05-13',
                path=record_path,
                text=record_text,
                supersedes='',
                superseded_by='',
            )
        ],
    )

    evidence_targets = [edge.target for edge in edges if edge.edge_type == 'evidence']
    assert evidence_targets == ['docs/proof/current.md']
