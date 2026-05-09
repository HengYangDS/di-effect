"""Tests for DocOS deprecated-document proposal runtime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.docs.docos.reporting.deprecated import generate_deprecated_proposals
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _setup(
    tmp_path: Path,
    entries: List[Dict[str, object]],
    files: Optional[Dict[str, str]] = None,
) -> Tuple[Path, Path]:
    """Create one catalog payload plus optional document files."""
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
    if files:
        for rel_path, content in files.items():
            path = tmp_path / rel_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
    output_path = tmp_path / 'proposals.md'
    return catalog_path, output_path


# ============================================================================
# Tests
# ============================================================================


def test_no_deprecated_docs(tmp_path: Path) -> None:
    catalog_path, output_path = _setup(
        tmp_path,
        [{'path': 'docs/README.md', 'zone': 'docs', 'exists': True}],
        {'docs/README.md': '# README\n'},
    )

    result = generate_deprecated_proposals(
        catalog_path=catalog_path,
        output_path=output_path,
        root=tmp_path,
        today=date(2026, 3, 25),
    )

    assert result['proposal_count'] == 0
    assert 'No archive proposals' in output_path.read_text('utf-8')


def test_deprecated_doc_proposed(tmp_path: Path) -> None:
    catalog_path, output_path = _setup(
        tmp_path,
        [{'path': 'docs/old.md', 'zone': 'docs', 'exists': True}],
        {'docs/old.md': '---\nstatus: deprecated\n---\n# Old doc\n'},
    )

    result = generate_deprecated_proposals(
        catalog_path=catalog_path,
        output_path=output_path,
        root=tmp_path,
        threshold_days=90,
        today=date(2026, 3, 25),
        last_modified_resolver=lambda _path, _root: date(2025, 10, 1),
    )

    assert result['proposal_count'] == 1
    assert 'docs/old.md' in output_path.read_text('utf-8')


def test_recently_deprecated_not_proposed(tmp_path: Path) -> None:
    catalog_path, output_path = _setup(
        tmp_path,
        [{'path': 'docs/new.md', 'zone': 'docs', 'exists': True}],
        {'docs/new.md': '---\nstatus: deprecated\n---\n# New dep\n'},
    )

    result = generate_deprecated_proposals(
        catalog_path=catalog_path,
        output_path=output_path,
        root=tmp_path,
        threshold_days=90,
        today=date(2026, 3, 25),
        last_modified_resolver=lambda _path, _root: date(2026, 3, 20),
    )

    assert result['proposal_count'] == 0
