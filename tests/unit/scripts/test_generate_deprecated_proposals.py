"""Test deprecated document proposal generator.

Responsibility: Verify generate_deprecated_proposals detects stale deprecated docs.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no git calls (mocked); no repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from unittest.mock import patch

from scripts.docs.generate_deprecated_proposals import _generate_deprecated_proposals
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _setup(
    tmp_path: Path,
    entries: List[Dict[str, object]],
    files: Optional[Dict[str, str]] = None,
):
    """Create catalog.json + optional doc files, return (catalog_path, output)."""
    cat = tmp_path / 'catalog.json'
    write_json_mapping_file(
        cat,
        {
            'entry_count': len(entries),
            'entries': entries,
            'collections': [],
        },
        indent=None,
    )
    if files:
        for rel, content in files.items():
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding='utf-8')
    out = tmp_path / 'proposals.md'
    return cat, out


# ============================================================================
# Tests
# ============================================================================


def test_no_deprecated_docs(tmp_path: Path):
    cat, out = _setup(
        tmp_path,
        [
            {'path': 'docs/README.md', 'zone': 'docs', 'exists': True},
        ],
        {'docs/README.md': '# README\n'},
    )

    result = _generate_deprecated_proposals(
        catalog_path=cat,
        output_path=out,
        root=tmp_path,
        today=date(2026, 3, 25),
    )
    assert result['proposal_count'] == 0
    assert 'No archive proposals' in out.read_text('utf-8')


def test_deprecated_doc_proposed(tmp_path: Path):
    cat, out = _setup(
        tmp_path,
        [
            {'path': 'docs/old.md', 'zone': 'docs', 'exists': True},
        ],
        {'docs/old.md': '---\nstatus: deprecated\n---\n# Old doc\n'},
    )

    with patch(
        'scripts.docs.generate_deprecated_proposals._git_last_modified',
        return_value=date(2025, 10, 1),
    ):
        result = _generate_deprecated_proposals(
            catalog_path=cat,
            output_path=out,
            root=tmp_path,
            threshold_days=90,
            today=date(2026, 3, 25),
        )
    assert result['proposal_count'] == 1
    assert 'docs/old.md' in out.read_text('utf-8')


def test_recently_deprecated_not_proposed(tmp_path: Path):
    cat, out = _setup(
        tmp_path,
        [
            {'path': 'docs/new.md', 'zone': 'docs', 'exists': True},
        ],
        {'docs/new.md': '---\nstatus: deprecated\n---\n# New dep\n'},
    )

    with patch(
        'scripts.docs.generate_deprecated_proposals._git_last_modified',
        return_value=date(2026, 3, 20),
    ):
        result = _generate_deprecated_proposals(
            catalog_path=cat,
            output_path=out,
            root=tmp_path,
            threshold_days=90,
            today=date(2026, 3, 25),
        )
    assert result['proposal_count'] == 0
