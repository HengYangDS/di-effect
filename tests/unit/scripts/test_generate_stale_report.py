"""Test stale document report generator.

Responsibility: Verify generate_stale_report detects overdue documents.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no git calls (mocked); no repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import date
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple
from unittest.mock import patch

from scripts.docs.generate_stale_report import _generate_stale_report

# ============================================================================
# Helpers
# ============================================================================


def _setup(
    tmp_path: Path,
    entries: List[Dict[str, object]],
    ownership: Dict[str, Dict[str, object]],
) -> Tuple[Path, Path, Path]:
    """Create catalog.json and ownership.toml fixtures."""
    catalog_path = tmp_path / 'catalog.json'
    catalog_path.write_text(
        json.dumps(
            {
                'entry_count': len(entries),
                'entries': entries,
                'collections': [],
            }
        ),
        encoding='utf-8',
    )

    own_lines = ['[defaults]', 'owner = "team-a"', 'review_cadence_days = 30']
    for section, data in ownership.items():
        if section == 'defaults':
            continue
        if section.startswith('zone.'):
            own_lines.append(f'[{section}]')
            for k, v in data.items():
                if isinstance(v, str):
                    own_lines.append(f'{k} = "{v}"')
                else:
                    own_lines.append(f'{k} = {v}')
    own_path = tmp_path / 'ownership.toml'
    own_path.write_text('\n'.join(own_lines) + '\n', encoding='utf-8')

    output_path = tmp_path / 'stale_report.md'
    return catalog_path, own_path, output_path


# ============================================================================
# Tests
# ============================================================================


def test_no_stale_documents(tmp_path: Path):
    entries = [
        {'path': 'docs/README.md', 'zone': 'docs', 'exists': True},
    ]
    cat, own, out = _setup(tmp_path, entries, {})

    with patch(
        'scripts.docs.generate_stale_report._git_last_modified',
        return_value=date(2026, 3, 20),
    ):
        result = _generate_stale_report(
            catalog_path=cat,
            ownership_path=own,
            output_path=out,
            today=date(2026, 3, 25),
        )

    assert result['total_stale'] == 0
    assert result['total_checked'] == 1
    content = out.read_text('utf-8')
    assert 'No stale documents found' in content


def test_stale_document_detected(tmp_path: Path):
    entries = [
        {'path': 'docs/old.md', 'zone': 'docs', 'exists': True},
    ]
    cat, own, out = _setup(tmp_path, entries, {})

    with patch(
        'scripts.docs.generate_stale_report._git_last_modified',
        return_value=date(2025, 12, 1),
    ):
        result = _generate_stale_report(
            catalog_path=cat,
            ownership_path=own,
            output_path=out,
            today=date(2026, 3, 25),
        )

    assert result['total_stale'] == 1
    assert result['total_checked'] == 1
    content = out.read_text('utf-8')
    assert 'docs/old.md' in content
    assert 'team-a' in content


def test_non_existing_entries_skipped(tmp_path: Path):
    entries = [
        {'path': 'docs/gone.md', 'zone': 'docs', 'exists': False},
    ]
    cat, own, out = _setup(tmp_path, entries, {})

    result = _generate_stale_report(
        catalog_path=cat,
        ownership_path=own,
        output_path=out,
        today=date(2026, 3, 25),
    )

    assert result['total_checked'] == 0
    assert result['total_stale'] == 0
