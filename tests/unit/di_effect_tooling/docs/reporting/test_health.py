"""Tests for DocOS health-report runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.docos.reporting.health import generate_health_report
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _setup(tmp_path: Path) -> object:
    catalog = tmp_path / 'catalog.json'
    write_json_mapping_file(
        catalog,
        {
            'generated': True,
            'entry_count': 3,
            'collections': [{'id': 'start'}],
            'entries': [
                {
                    'path': 'a.md',
                    'zone': 'ARCH',
                    'exists': True,
                    'knowledge_class': 'reference',
                    'authority': 'canonical',
                    'type': 'spec',
                },
                {
                    'path': 'b.md',
                    'zone': 'GUIDE',
                    'exists': True,
                    'knowledge_class': 'howto',
                    'authority': 'canonical',
                    'type': 'guide',
                },
                {
                    'path': 'c.yaml',
                    'zone': 'skills',
                    'exists': True,
                    'knowledge_class': 'reference',
                    'authority': 'canonical',
                    'type': 'machine-config',
                },
            ],
        },
        indent=None,
    )
    manifest = tmp_path / 'manifest.json'
    write_json_mapping_file(
        manifest,
        {
            'generated': True,
            'stable_paths': [
                {'path': 'rules/agents.md', 'exists': True},
                {'path': 'missing.md', 'exists': False},
            ],
            'stable_path_count': 2,
            'machine_docs': [{'path': 'c.yaml', 'zone': 'skills'}],
            'machine_doc_count': 1,
        },
        indent=None,
    )
    output = tmp_path / 'report.md'
    return catalog, manifest, output


def _table_has(text: str, left: str, right: str) -> bool:
    return any(left in line and right in line and '|' in line for line in text.splitlines())


# ============================================================================
# Tests
# ============================================================================


def test_generate_health_report_creates_file(tmp_path: Path) -> None:
    catalog, manifest, output = _setup(tmp_path)

    result = generate_health_report(catalog, manifest, output)

    assert result.is_file()


def test_generate_health_report_contains_metrics(tmp_path: Path) -> None:
    catalog, manifest, output = _setup(tmp_path)

    generate_health_report(catalog, manifest, output)

    text = output.read_text('utf-8')
    assert '- **Last Updated**:' not in text
    assert '- **Generated**:' not in text
    assert _table_has(text, 'Total documents', '3')
    assert '100.0%' in text
    assert _table_has(text, 'Machine documents', '1')
    assert _table_has(text, 'Human documents', '2')
    assert _table_has(text, 'Stable paths', '2')
    assert _table_has(text, 'Collections', '1')


def test_generate_health_report_contains_zone_distribution(tmp_path: Path) -> None:
    catalog, manifest, output = _setup(tmp_path)

    generate_health_report(catalog, manifest, output)

    text = output.read_text('utf-8')
    assert 'ARCH' in text
    assert 'GUIDE' in text
    assert 'skills' in text
