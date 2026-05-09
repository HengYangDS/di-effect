"""DocOS health report generation."""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.docs.docos.reporting.markdown import render_markdown_table
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Public API
# ============================================================================


def generate_health_report(catalog_path: Path, manifest_path: Path, output_path: Path) -> Path:
    """Generate a DocOS health report from catalog and manifest artifacts."""
    catalog = load_json_mapping(catalog_path, encoding='utf-8')
    manifest = load_json_mapping(manifest_path, encoding='utf-8')
    entries = mapping_sequence(catalog.get('entries', []))
    existing_entries = [entry for entry in entries if entry.get('exists', False)]
    machine_docs = mapping_sequence(manifest.get('machine_docs', []))
    stable_paths = mapping_sequence(manifest.get('stable_paths', []))
    collections = mapping_sequence(catalog.get('collections', []))
    existing_percent = 0.0 if not entries else len(existing_entries) * 100.0 / len(entries)
    lines = [
        '# DocOS Health Report',
        '',
        '## Summary',
        '',
        render_markdown_table(
            ['Metric', 'Value'],
            [
                ('Total documents', len(entries)),
                ('Existing documents', f'{existing_percent:.1f}%'),
                ('Machine documents', len(machine_docs)),
                ('Human documents', max(0, len(entries) - len(machine_docs))),
                ('Stable paths', len(stable_paths)),
                ('Collections', len(collections)),
            ],
        ).rstrip(),
        '',
        '## Zone Distribution',
        '',
        render_markdown_table(['Zone', 'Documents'], _zone_rows(entries)).rstrip(),
        '',
    ]
    write_text_path(output_path, '\n'.join(lines), encoding='utf-8')
    return output_path


# ============================================================================
# Private Helpers
# ============================================================================


def _zone_rows(entries: List[Dict[str, object]]) -> List[tuple]:
    counts = Counter(str(entry.get('zone', 'unknown')) for entry in entries)
    return [(zone, counts[zone]) for zone in sorted(counts)]
