"""Test catalog-driven toctree generator.

Responsibility: Verify generate_toctree produces valid RST from catalog.json.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from scripts.docs.generate_toctree import _generate_toctree
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _catalog(tmp_path: Path, entries: List[Dict[str, object]]) -> Path:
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
    return cat


# ============================================================================
# Tests
# ============================================================================


def test_generates_zones(tmp_path: Path):
    cat = _catalog(
        tmp_path,
        [
            {'path': 'architecture/arch.md', 'zone': 'ARCH', 'exists': True},
            {'path': 'guides/setup.md', 'zone': 'GUIDE', 'exists': True},
        ],
    )
    out = tmp_path / 'nav.rst'
    result = _generate_toctree(catalog_path=cat, output_path=out)
    assert result['zone_count'] == 2
    assert result['entry_count'] == 2
    content = out.read_text('utf-8')
    assert 'Architecture' in content
    assert 'Guides' in content
    assert '/architecture/arch' in content


def test_skips_non_existing(tmp_path: Path):
    cat = _catalog(
        tmp_path,
        [
            {'path': 'a.md', 'zone': 'GUIDE', 'exists': True},
            {'path': 'b.md', 'zone': 'GUIDE', 'exists': False},
        ],
    )
    out = tmp_path / 'nav.rst'
    result = _generate_toctree(catalog_path=cat, output_path=out)
    assert result['entry_count'] == 1


def test_empty_catalog(tmp_path: Path):
    cat = _catalog(tmp_path, [])
    out = tmp_path / 'nav.rst'
    result = _generate_toctree(catalog_path=cat, output_path=out)
    assert result['zone_count'] == 0
    assert result['entry_count'] == 0
