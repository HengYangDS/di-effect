"""Test DocOS health report generation.

Responsibility: Verify health report generation and content correctness.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.docs.generate_health_report import _generate_health_report

# ============================================================================
# Helpers
# ============================================================================


def _setup(tmp_path: Path) -> tuple:
    catalog = tmp_path / 'catalog.json'
    catalog.write_text(
        json.dumps(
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
            }
        ),
        encoding='utf-8',
    )
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(
        json.dumps(
            {
                'generated': True,
                'stable_paths': [
                    {'path': 'rules/agents.md', 'exists': True},
                    {'path': 'missing.md', 'exists': False},
                ],
                'stable_path_count': 2,
                'machine_docs': [{'path': 'c.yaml', 'zone': 'skills'}],
                'machine_doc_count': 1,
            }
        ),
        encoding='utf-8',
    )
    output = tmp_path / 'report.md'
    return catalog, manifest, output


def _table_has(text: str, left: str, right: str) -> bool:
    """Check that a Markdown table row contains *left* and *right* in the same row."""
    return any(left in line and right in line and '|' in line for line in text.splitlines())


# ============================================================================
# Tests
# ============================================================================


def test_health_report_creates_file(tmp_path: Path):
    catalog, manifest, output = _setup(tmp_path)
    result = _generate_health_report(catalog, manifest, output)
    assert result.is_file()


def test_health_report_contains_metrics(tmp_path: Path):
    catalog, manifest, output = _setup(tmp_path)
    _generate_health_report(catalog, manifest, output)
    text = output.read_text('utf-8')
    assert '- **Last Updated**:' not in text
    assert '- **Generated**:' not in text
    assert _table_has(text, 'Total documents', '3')
    assert '100.0%' in text
    assert _table_has(text, 'Machine documents', '1')
    assert _table_has(text, 'Human documents', '2')
    assert _table_has(text, 'Stable paths', '2')
    assert _table_has(text, 'Collections', '1')


def test_health_report_zone_distribution(tmp_path: Path):
    catalog, manifest, output = _setup(tmp_path)
    _generate_health_report(catalog, manifest, output)
    text = output.read_text('utf-8')
    assert 'ARCH' in text
    assert 'GUIDE' in text
    assert 'skills' in text
