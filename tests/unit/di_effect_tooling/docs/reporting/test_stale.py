"""Tests for DocOS stale-report runtime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.docs.docos.reporting.stale import generate_stale_report
from tests._json import write_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _setup(
    tmp_path: Path,
    entries: List[Dict[str, object]],
    ownership: Dict[str, Dict[str, object]],
) -> Tuple[Path, Path, Path]:
    catalog_path = tmp_path / 'catalog.json'
    write_json_mapping_file(
        catalog_path,
        {
            'entry_count': len(entries),
            'entries': entries,
            'collections': [],
        },
        indent=None,
    )

    own_lines = ['[defaults]', 'owner = "team-a"', 'review_cadence_days = 30']
    for section, data in ownership.items():
        if section == 'defaults':
            continue
        if section.startswith('zone.'):
            own_lines.append(f'[{section}]')
            for key, value in data.items():
                if isinstance(value, str):
                    own_lines.append(f'{key} = "{value}"')
                else:
                    own_lines.append(f'{key} = {value}')
    own_path = tmp_path / 'ownership.toml'
    write_toml_mapping_text_file(own_path, '\n'.join(own_lines) + '\n')

    output_path = tmp_path / 'stale_report.md'
    return catalog_path, own_path, output_path


# ============================================================================
# Tests
# ============================================================================


def test_generate_stale_report_detects_no_stale_documents(tmp_path: Path) -> None:
    entries = [{'path': 'docs/README.md', 'zone': 'docs', 'exists': True}]
    catalog_path, ownership_path, output_path = _setup(tmp_path, entries, {})

    result = generate_stale_report(
        catalog_path=catalog_path,
        ownership_path=ownership_path,
        output_path=output_path,
        today=date(2026, 3, 25),
        last_modified_resolver=lambda _path, _root: date(2026, 3, 20),
    )

    assert result['total_stale'] == 0
    assert result['total_checked'] == 1
    assert 'No stale documents found' in output_path.read_text('utf-8')


def test_generate_stale_report_detects_overdue_document(tmp_path: Path) -> None:
    entries = [{'path': 'docs/old.md', 'zone': 'docs', 'exists': True}]
    catalog_path, ownership_path, output_path = _setup(tmp_path, entries, {})

    result = generate_stale_report(
        catalog_path=catalog_path,
        ownership_path=ownership_path,
        output_path=output_path,
        today=date(2026, 3, 25),
        last_modified_resolver=lambda _path, _root: date(2025, 12, 1),
    )

    assert result['total_stale'] == 1
    assert result['total_checked'] == 1
    content = output_path.read_text('utf-8')
    assert 'docs/old.md' in content
    assert 'team-a' in content


def test_generate_stale_report_skips_missing_entries(tmp_path: Path) -> None:
    entries = [{'path': 'docs/gone.md', 'zone': 'docs', 'exists': False}]
    catalog_path, ownership_path, output_path = _setup(tmp_path, entries, {})

    result = generate_stale_report(
        catalog_path=catalog_path,
        ownership_path=ownership_path,
        output_path=output_path,
        today=date(2026, 3, 25),
    )

    assert result['total_checked'] == 0
    assert result['total_stale'] == 0
